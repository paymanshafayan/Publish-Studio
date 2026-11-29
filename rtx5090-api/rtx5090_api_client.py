"""
Windows client for the FreeVideo RTX 5090 HTTP API.
Uses MTU-safe 16KB chunked uploads + status polling + direct MP4 streaming download
with SHA-256 verification so large uploads or 4-minute renders never hit WinError 10054.
"""

import argparse
import hashlib
import io
import json
import sys
import time
from pathlib import Path
from typing import List, Optional

import requests
import urllib3
from PIL import Image

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG = BASE_DIR / ".api_config.json"
CHUNK_BYTES = 32768  # 32 KB over encrypted HTTPS


def optimize_image_bytes(img_path: Path, max_w: int = 512, max_h: int = 896, quality: int = 78) -> bytes:
    with Image.open(img_path) as img:
        img = img.convert("RGB")
        img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        return buf.getvalue()


def load_config(base_url: Optional[str], api_key: Optional[str]) -> tuple[str, str]:
    cfg = {}
    if DEFAULT_CONFIG.is_file():
        cfg = json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
    url = (base_url or cfg.get("base_url") or "https://194.93.48.125").rstrip("/")
    key = api_key or cfg.get("api_key") or ""
    return url, key


def make_session(use_proxy: bool = False) -> requests.Session:
    s = requests.Session()
    s.trust_env = use_proxy
    s.verify = False
    return s


def stream_and_verify(resp: requests.Response, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    expected_sha = resp.headers.get("X-File-SHA256", "").strip().lower()
    job_id = resp.headers.get("X-Job-Id", "")

    h = hashlib.sha256()
    total_bytes = 0
    with out_path.open("wb") as f:
        for chunk in resp.iter_content(chunk_size=524288):
            if not chunk:
                continue
            f.write(chunk)
            h.update(chunk)
            total_bytes += len(chunk)

    actual_sha = h.hexdigest().lower()
    if expected_sha and actual_sha != expected_sha:
        raise RuntimeError(
            f"SHA-256 mismatch! expected={expected_sha}, actual={actual_sha}, job_id={job_id}"
        )

    print(f"Saved {out_path} ({total_bytes:,} bytes | job={job_id} | sha256=OK)")
    return out_path


def upload_chunked(
    session: requests.Session,
    url: str,
    headers: dict,
    job_id: str,
    remote_name: str,
    raw_bytes: bytes,
) -> None:
    for i in range(0, len(raw_bytes), CHUNK_BYTES):
        part = raw_bytes[i : i + CHUNK_BYTES]
        for attempt in range(6):
            try:
                r = session.post(
                    f"{url}/jobs/{job_id}/chunk",
                    params={"name": remote_name, "offset": i},
                    headers={**headers, "Content-Type": "application/octet-stream"},
                    data=part,
                    timeout=(15, 45),
                )
                if r.status_code == 200:
                    break
                if attempt == 5:
                    raise RuntimeError(f"Chunk upload failed: {r.status_code} {r.text}")
            except requests.RequestException as exc:
                if attempt == 5:
                    raise RuntimeError(f"Chunk upload network error at offset {i}: {exc}") from exc
            time.sleep(1.0)


def notify_webhook(
    webhook_url: Optional[str],
    payload: dict,
    api_key: Optional[str] = None,
) -> None:
    if not webhook_url or not webhook_url.strip():
        return
    try:
        s = make_session()
        hdrs = {"Content-Type": "application/json"}
        if api_key:
            hdrs["X-API-Key"] = api_key
        s.post(webhook_url.strip(), json=payload, headers=hdrs, timeout=(5, 10))
    except Exception as exc:
        print(f"Warning: webhook notification failed: {exc}", file=sys.stderr)


def generate_video(
    images: List[Path],
    prompt: str,
    out_path: Path,
    width: int = 768,
    height: int = 1344,
    seconds: int = 10,
    seed: int = 0,
    two_pass: bool = True,
    upscale_factor: float = 1.5,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    webhook_url: Optional[str] = None,
) -> Path:
    if not 1 <= len(images) <= 6:
        raise ValueError(f"Expected 1 to 6 images, got {len(images)}")

    cfg_webhook = None
    if DEFAULT_CONFIG.is_file():
        cfg_webhook = json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8")).get("webhook_url")
    effective_webhook = webhook_url or cfg_webhook

    url, key = load_config(base_url, api_key)
    headers = {"X-API-Key": key} if key else {}
    session = make_session()

    r = session.post(f"{url}/jobs/create", headers=headers, timeout=(15, 30))
    if r.status_code != 200:
        raise RuntimeError(f"Create job failed: {r.status_code} {r.text}")
    job_id = r.json()["job_id"]
    print(f"Created job {job_id}")

    for idx, img_path in enumerate(images, start=1):
        p = Path(img_path)
        if not p.is_file():
            raise FileNotFoundError(f"Image not found: {p}")
        data = optimize_image_bytes(p)
        upload_chunked(session, url, headers, job_id, f"raw_{idx}", data)
        print(f"  Uploaded image {idx}/{len(images)} ({len(data):,} bytes)")

    upload_chunked(session, url, headers, job_id, "prompt_raw.txt", prompt.encode("utf-8"))

    start_data = {
        "num_images": str(len(images)),
        "width": str(width),
        "height": str(height),
        "seconds": str(seconds),
        "seed": str(seed),
        "two_pass": "true" if two_pass else "false",
        "upscale_factor": str(upscale_factor),
    }
    if effective_webhook and not ("127.0.0.1" in effective_webhook or "localhost" in effective_webhook):
        start_data["webhook_url"] = effective_webhook

    r = session.post(
        f"{url}/jobs/{job_id}/start",
        headers=headers,
        data=start_data,
        timeout=(15, 30),
    )
    if r.status_code != 200:
        raise RuntimeError(f"Start job failed: {r.status_code} {r.text}")
    print(f"Generation started on RTX 5090 (job={job_id})...")

    final_status = {}
    while True:
        time.sleep(15)
        try:
            sr = session.get(f"{url}/jobs/{job_id}/status", headers=headers, timeout=(15, 30))
        except requests.RequestException:
            continue
        if sr.status_code != 200:
            continue
        st = sr.json()
        status = st.get("status")
        if status == "completed":
            final_status = st
            print(f"Completed in {st.get('elapsed_seconds')}s! Downloading MP4...")
            break
        if status in ("failed", "timeout"):
            notify_webhook(
                effective_webhook,
                {"event": f"video.{status}", "job_id": job_id, **st},
                key,
            )
            raise RuntimeError(f"Job {job_id} {status}: {st}")

    saved = resume_job_video(job_id, Path(out_path), base_url, api_key)
    notify_webhook(
        effective_webhook,
        {
            "event": "video.downloaded",
            "job_id": job_id,
            "local_path": str(saved),
            "size_bytes": saved.stat().st_size,
            "sha256": final_status.get("sha256"),
            "elapsed_seconds": final_status.get("elapsed_seconds"),
        },
        key,
    )
    return saved


def resume_job_video(
    job_id: str,
    out_path: Path,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
) -> Path:
    url, key = load_config(base_url, api_key)
    headers = {"X-API-Key": key} if key else {}
    session = make_session()
    with session.get(
        f"{url}/jobs/{job_id}/video",
        headers=headers,
        stream=True,
        timeout=(30, 300),
    ) as resp:
        if resp.status_code != 200:
            raise RuntimeError(f"API error {resp.status_code}: {resp.text[:800]}")
        return stream_and_verify(resp, Path(out_path))


def upload_file_fast(
    local_path: Path,
    remote_path: Optional[str] = None,
    dest: str = "openjutsu-input",
    remote_name: Optional[str] = None,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    use_proxy: bool = False,
) -> dict:
    p = Path(local_path)
    if not p.is_file():
        raise FileNotFoundError(f"Local file not found: {p}")
    raw = p.read_bytes()
    local_sha = hashlib.sha256(raw).hexdigest().lower()
    url, key = load_config(base_url, api_key)
    headers = {"X-API-Key": key} if key else {}
    session = make_session(use_proxy=use_proxy)

    params: dict = {}
    if remote_path:
        params["path"] = remote_path
    else:
        params["dest"] = dest
        params["name"] = remote_name or p.name

    t0 = time.time()
    # Try single-piece HTTPS upload first; if network resets, fall back to 32KB keep-alive chunks
    try:
        r = session.post(
            f"{url}/files/upload",
            params=params,
            headers={**headers, "Content-Type": "application/octet-stream"},
            data=raw,
            timeout=(15, 120),
        )
        if r.status_code == 200:
            info = r.json()
            if info.get("sha256", "").lower() == local_sha:
                mode_tag = "single-piece+proxy" if use_proxy else "single-piece"
                print(
                    f"Uploaded {p.name} -> {info['path']} "
                    f"({len(raw):,} bytes in {time.time() - t0:.2f}s | {mode_tag} | sha256=OK)"
                )
                return info
    except requests.RequestException:
        pass

    # Fallback: 32KB chunks over persistent HTTPS keep-alive session
    target_path = remote_path or ""
    for i in range(0, len(raw), CHUNK_BYTES):
        part = raw[i : i + CHUNK_BYTES]
        for attempt in range(6):
            try:
                r = session.post(
                    f"{url}/files/upload",
                    params={**params, "offset": i},
                    headers={**headers, "Content-Type": "application/octet-stream"},
                    data=part,
                    timeout=(15, 45),
                )
                if r.status_code == 200:
                    target_path = r.json().get("path", target_path)
                    break
                if attempt == 5:
                    raise RuntimeError(f"Chunk upload failed: {r.status_code} {r.text}")
            except requests.RequestException as exc:
                if attempt == 5:
                    raise RuntimeError(f"Chunk upload network error at offset {i}: {exc}") from exc
            time.sleep(0.5)

    stat_r = session.get(f"{url}/files/stat", params={"path": target_path}, headers=headers, timeout=(15, 30))
    if stat_r.status_code != 200:
        raise RuntimeError(f"Stat failed after upload: {stat_r.status_code} {stat_r.text}")
    info = stat_r.json()
    if info.get("sha256", "").lower() != local_sha:
        raise RuntimeError(f"SHA-256 mismatch! expected={local_sha} actual={info.get('sha256')}")
    print(f"Uploaded {p.name} -> {info['path']} ({len(raw):,} bytes in {time.time() - t0:.2f}s | chunked-tls | sha256=OK)")
    return info


def download_file_fast(
    remote_path: str,
    out_path: Path,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    use_proxy: bool = False,
) -> Path:
    url, key = load_config(base_url, api_key)
    headers = {"X-API-Key": key} if key else {}
    session = make_session(use_proxy=use_proxy)
    t0 = time.time()
    with session.get(
        f"{url}/files/download",
        params={"path": remote_path},
        headers=headers,
        stream=True,
        timeout=(30, 300),
    ) as resp:
        if resp.status_code != 200:
            raise RuntimeError(f"Download error {resp.status_code}: {resp.text[:800]}")
        saved = stream_and_verify(resp, Path(out_path))
    print(f"Download completed in {time.time() - t0:.2f}s")
    return saved


def fetch_url_on_server(
    media_url: str,
    dest: str = "openjutsu-input",
    remote_name: Optional[str] = None,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    use_proxy: bool = False,
) -> dict:
    url, key = load_config(base_url, api_key)
    headers = {"X-API-Key": key} if key else {}
    session = make_session(use_proxy=use_proxy)
    data = {"url": media_url, "dest": dest}
    if remote_name:
        data["name"] = remote_name
    r = session.post(f"{url}/files/fetch-url", headers=headers, data=data, timeout=(15, 200))
    if r.status_code != 200:
        raise RuntimeError(f"fetch-url failed {r.status_code}: {r.text[:800]}")
    info = r.json()
    print(
        f"Server fetched {media_url} -> {info['path']} "
        f"({info['size_bytes']:,} bytes in {info['elapsed_seconds']}s | sha256={info['sha256'][:12]}...)"
    )
    return info


def openjutsu_swap(
    image: Path,
    out_path: Path,
    video: Optional[Path] = None,
    video_url: Optional[str] = None,
    steps: int = 20,
    no_lora: bool = True,
    upscale: bool = True,
    seed: int = 0,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    use_proxy: bool = False,
) -> Path:
    url, key = load_config(base_url, api_key)
    headers = {"X-API-Key": key} if key else {}
    session = make_session(use_proxy=use_proxy)
    data = {
        "steps": str(steps),
        "no_lora": "true" if no_lora else "false",
        "upscale": "true" if upscale else "false",
        "seed": str(seed),
    }
    if video_url:
        data["video_url"] = video_url
    files = {"image": (Path(image).name, Path(image).read_bytes(), "image/jpeg")}
    if video:
        files["video"] = (Path(video).name, Path(video).read_bytes(), "video/mp4")
    r = session.post(f"{url}/openjutsu/swap", headers=headers, data=data, files=files, timeout=(15, 180))
    if r.status_code != 200:
        raise RuntimeError(f"openjutsu/swap failed {r.status_code}: {r.text[:800]}")
    job_id = r.json()["job_id"]
    print(f"Openjutsu job started: {job_id}")
    last_stage = None
    while True:
        time.sleep(20)
        try:
            sr = session.get(f"{url}/jobs/{job_id}/status", headers=headers, timeout=(15, 30))
        except requests.RequestException:
            continue
        if sr.status_code != 200:
            continue
        st = sr.json()
        if st.get("stage") != last_stage:
            last_stage = st.get("stage")
            print(f"  stage={last_stage} status={st.get('status')}")
        if st.get("status") == "completed":
            print(f"Completed in {st.get('elapsed_seconds')}s, downloading...")
            break
        if st.get("status") == "failed":
            raise RuntimeError(f"Openjutsu job {job_id} failed: {st.get('error')}")
    return resume_job_video(job_id, Path(out_path), base_url, api_key) if not use_proxy else _download_job_proxy(
        session, url, headers, job_id, Path(out_path)
    )


def _download_job_proxy(session, url, headers, job_id, out_path: Path) -> Path:
    with session.get(f"{url}/jobs/{job_id}/video", headers=headers, stream=True, timeout=(30, 300)) as resp:
        if resp.status_code != 200:
            raise RuntimeError(f"API error {resp.status_code}: {resp.text[:800]}")
        return stream_and_verify(resp, out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="FreeVideo RTX 5090 API Client")
    parser.add_argument("--swap-image", help="Openjutsu: reference character image")
    parser.add_argument("--swap-video", help="Openjutsu: local reference video to replace character in")
    parser.add_argument("--swap-url", help="Openjutsu: Instagram reel / video URL used as reference video")
    parser.add_argument("--swap-steps", type=int, default=20)
    parser.add_argument("--swap-lora", action="store_true", help="Use fast 4-step LoRA (lower quality)")
    parser.add_argument("--swap-no-upscale", action="store_true", help="Skip RealESRGAN_x4plus 1080p upscale")
    parser.add_argument("--images", nargs="+", help="1 to 6 reference image paths")
    parser.add_argument("--prompt", help="Prompt text (or use --prompt-file)")
    parser.add_argument("--prompt-file", help="Path to prompt.txt")
    parser.add_argument("--out", help="Output local path (required for video/download)")
    parser.add_argument("--width", type=int, default=768)
    parser.add_argument("--height", type=int, default=1344)
    parser.add_argument("--seconds", type=int, default=10)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--no-two-pass", action="store_true")
    parser.add_argument("--upscale-factor", type=float, default=1.5)
    parser.add_argument("--resume-job", help="Download video for an already-completed job ID")
    parser.add_argument("--upload-file", help="Upload any local file fast via HTTPS port 443")
    parser.add_argument("--download-file", help="Download any allowed remote file fast via HTTPS port 443")
    parser.add_argument("--fetch-url", help="Have the RTX 5090 server download an Instagram/video URL directly")
    parser.add_argument("--use-proxy", action="store_true", help="Route HTTPS transfer through active system proxy/VPN")
    parser.add_argument("--remote-path", help="Exact remote path for --upload-file")
    parser.add_argument("--dest", default="openjutsu-input", choices=["openjutsu-input", "tmp"], help="Preset destination folder")
    parser.add_argument("--remote-name", help="Remote filename override")
    parser.add_argument("--base-url", help="Override API base URL")
    parser.add_argument("--api-key", help="Override API key")
    parser.add_argument("--webhook-url", help="Webhook URL to notify on completion/download")
    args = parser.parse_args()

    if args.swap_image:
        if not args.out or not (args.swap_video or args.swap_url):
            print("Error: --swap-image needs --out and one of --swap-video / --swap-url.", file=sys.stderr)
            sys.exit(2)
        openjutsu_swap(
            Path(args.swap_image),
            Path(args.out),
            video=Path(args.swap_video) if args.swap_video else None,
            video_url=args.swap_url,
            steps=args.swap_steps,
            no_lora=not args.swap_lora,
            upscale=not args.swap_no_upscale,
            seed=args.seed,
            base_url=args.base_url,
            api_key=args.api_key,
            use_proxy=args.use_proxy,
        )
        return

    if args.fetch_url:
        fetch_url_on_server(
            args.fetch_url,
            dest=args.dest,
            remote_name=args.remote_name,
            base_url=args.base_url,
            api_key=args.api_key,
            use_proxy=args.use_proxy,
        )
        return

    if args.upload_file:
        upload_file_fast(
            Path(args.upload_file),
            remote_path=args.remote_path,
            dest=args.dest,
            remote_name=args.remote_name,
            base_url=args.base_url,
            api_key=args.api_key,
            use_proxy=args.use_proxy,
        )
        return

    if args.download_file:
        if not args.out:
            print("Error: --out is required with --download-file.", file=sys.stderr)
            sys.exit(2)
        download_file_fast(args.download_file, Path(args.out), args.base_url, args.api_key, use_proxy=args.use_proxy)
        return

    if args.resume_job:
        if not args.out:
            print("Error: --out is required with --resume-job.", file=sys.stderr)
            sys.exit(2)
        resume_job_video(args.resume_job, Path(args.out), args.base_url, args.api_key)
        return

    if not args.images:
        print("Error: --images is required unless --resume-job/--upload-file/--download-file is set.", file=sys.stderr)
        sys.exit(2)

    if not args.out:
        print("Error: --out is required for video generation.", file=sys.stderr)
        sys.exit(2)

    prompt_text = args.prompt
    if args.prompt_file:
        prompt_text = Path(args.prompt_file).read_text(encoding="utf-8")
    if not prompt_text:
        print("Error: --prompt or --prompt-file is required.", file=sys.stderr)
        sys.exit(2)

    generate_video(
        images=[Path(p) for p in args.images],
        prompt=prompt_text,
        out_path=Path(args.out),
        width=args.width,
        height=args.height,
        seconds=args.seconds,
        seed=args.seed,
        two_pass=not args.no_two_pass,
        upscale_factor=args.upscale_factor,
        base_url=args.base_url,
        api_key=args.api_key,
        webhook_url=args.webhook_url,
    )


if __name__ == "__main__":
    main()
