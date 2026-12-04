#!/usr/bin/env python3
"""
Fast one-command WanGP render client for RTX 5090 (I2V & V2V, LTX 2.5 & MiniMax-H3).

Features:
- Checks live Cloudflare tunnel URL and proxy mode automatically.
- Uploads local image/video via chunked HTTPS (or passes server /tmp/... paths directly).
- Enqueues render job into sequential server FIFO queue (`POST /wangp/render`).
- Waits via real-time SSE (`GET /wangp/events/{job_id}`) with zero polling and zero sleep timers.
- Auto-downloads the finished MP4 to `C:\\Jinus-Media\\` the instant the server finishes.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from rtx5090_api_client import (
    download_file_fast,
    load_config,
    make_session,
    upload_file_fast,
)
from upload_to_server import detect_proxy_mode, get_live_tunnel_url

DEFAULT_OUT_DIR = Path(r"C:\Jinus-Media")


def _prepare_media(
    path_str: Optional[str],
    remote_prefix: str,
    base_url: str,
    api_key: str,
    use_proxy: bool,
) -> Optional[str]:
    if not path_str:
        return None
    s = path_str.strip().strip('"')
    if s.startswith(("/", "assets://", "Assets/", "Assets\\", "assets/", "assets\\")):
        return s
    local_path = Path(s)
    if not local_path.is_file():
        raise FileNotFoundError(f"Local media file not found: {local_path}")
    remote_path = f"/tmp/{remote_prefix}_{local_path.name}"
    upload_file_fast(
        local_path=local_path,
        base_url=base_url,
        api_key=api_key,
        remote_path=remote_path,
        use_proxy=use_proxy,
    )
    return remote_path


def wait_sse_and_download(
    session,
    base_url: str,
    api_key: str,
    job_id: str,
    out_path: Optional[Path],
    use_proxy: bool,
) -> int:
    headers = {"Accept": "text/event-stream"}
    if api_key:
        headers["X-API-Key"] = api_key

    url = f"{base_url}/wangp/events/{job_id}"
    print(f"[SSE] Listening for instant completion: {job_id}")
    with session.get(url, headers=headers, stream=True, timeout=(15, 600)) as resp:
        if resp.status_code != 200:
            raise RuntimeError(f"SSE error {resp.status_code}: {resp.text[:300]}")
        event_name = "message"
        for raw_line in resp.iter_lines(decode_unicode=True):
            if raw_line is None:
                continue
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("event:"):
                event_name = line[6:].strip()
            elif line.startswith("data:"):
                data = json.loads(line[5:].strip())
                if event_name == "done":
                    status = data.get("status")
                    if status != "completed":
                        print(f"[FAILED] {data.get('error')}", file=sys.stderr)
                        return 1
                    dl_remote = data["download_path"]
                    target = out_path or (DEFAULT_OUT_DIR / f"{job_id}.mp4")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    print(
                        f"[DONE] Rendered in {data.get('elapsed_seconds')}s "
                        f"({data.get('size_bytes')} bytes). Downloading -> {target}"
                    )
                    for attempt in range(1, 4):
                        try:
                            download_file_fast(
                                dl_remote,
                                target,
                                base_url,
                                api_key,
                                use_proxy=use_proxy,
                            )
                            return 0
                        except Exception as exc:
                            if attempt == 3:
                                raise
                            print(f"[RETRY {attempt}/3] Download interrupted ({exc}), retrying...")
    raise RuntimeError("SSE stream closed before completion event")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Fast one-command I2V/V2V render via RTX 5090 queue + SSE webhook."
    )
    parser.add_argument("--mode", required=True, choices=["i2v", "v2v"], help="i2v or v2v")
    parser.add_argument(
        "--model",
        default="ltx-2.5",
        choices=["ltx-2.5", "minimax-h3"],
        help="ltx-2.5 or minimax-h3",
    )
    parser.add_argument(
        "--v2v-type",
        default="swap",
        choices=["swap", "continue", "control"],
        help="For V2V: swap, continue, or control",
    )
    parser.add_argument("--prompt", required=True, help="Generation prompt")
    parser.add_argument("--image", help="Local image path, assets://..., Assets/..., or server /tmp/... path")
    parser.add_argument(
        "--images",
        nargs="+",
        help="Up to 4 reference images (repeat --images or pass several paths). "
             "Order matters: <Picture 1>, <Picture 2>, ...",
    )
    parser.add_argument("--video", help="Local video path, Instagram/web URL, assets://..., or /tmp/... path")
    parser.add_argument(
        "--videos",
        nargs="+",
        help="Up to 3 reference videos (minimax-h3 only).",
    )
    parser.add_argument("--video-url", help="Instagram or web video URL to download directly on server")
    parser.add_argument("--resolution", default="704x1280", help="Output WxH (default 704x1280)")
    parser.add_argument("--length", type=int, help="Video length in frames (e.g. 81, 121, 243)")
    parser.add_argument("--steps", type=int, help="Inference steps (default 8 for LTX 2.5)")
    parser.add_argument("--strength", type=float, help="Control video strength (0.0 - 1.0)")
    parser.add_argument("--no-audio", action="store_true", help="Disable audio generation")
    parser.add_argument("--webhook-url", help="Optional webhook URL to POST completion payload")
    parser.add_argument("--out", help="Local output MP4 path (default C:\\Jinus-Media\\<job_id>.mp4)")
    parser.add_argument("--no-wait", action="store_true", help="Enqueue job and return immediately")
    parser.add_argument("--api-key", help="Override API key")
    args = parser.parse_args()

    tunnel_url = get_live_tunnel_url()
    use_proxy = detect_proxy_mode(tunnel_url)
    _, api_key = load_config(tunnel_url, args.api_key)
    session = make_session(use_proxy=use_proxy)

    video_url = args.video_url
    video_arg = args.video
    if video_arg and video_arg.strip().startswith(("http://", "https://")):
        video_url = video_arg.strip()
        video_arg = None

    # ---- reference images: --images wins, then --image
    image_list = list(args.images or [])
    if args.image and args.image not in image_list:
        image_list.insert(0, args.image)
    if len(image_list) > 4:
        print(f"ERROR: at most 4 reference images are allowed (got {len(image_list)})", file=sys.stderr)
        return 1

    video_list = list(args.videos or [])
    if video_arg and video_arg not in video_list:
        video_list.insert(0, video_arg)
    if len(video_list) > 3:
        print(f"ERROR: at most 3 reference videos are allowed (got {len(video_list)})", file=sys.stderr)
        return 1

    image_remotes = [
        _prepare_media(p, f"fast_img{i}" if i else "fast_img", tunnel_url, api_key, use_proxy)
        for i, p in enumerate(image_list)
    ]
    video_remotes = [
        _prepare_media(p, f"fast_vid{i}" if i else "fast_vid", tunnel_url, api_key, use_proxy)
        for i, p in enumerate(video_list)
    ]
    image_remote = image_remotes[0] if image_remotes else None
    video_remote = video_remotes[0] if video_remotes else None

    form_data = {
        "mode": args.mode,
        "model": args.model,
        "v2v_type": args.v2v_type,
        "prompt": args.prompt,
        "resolution": args.resolution,
        "audio": "false" if args.no_audio else "true",
    }
    if args.length is not None:
        form_data["video_length"] = str(args.length)
    if args.steps is not None:
        form_data["steps"] = str(args.steps)
    if args.strength is not None:
        form_data["strength"] = str(args.strength)
    if args.webhook_url:
        form_data["webhook_url"] = args.webhook_url
    if image_remote:
        form_data["image_path"] = image_remote
    if len(image_remotes) > 1:
        form_data["image_paths"] = json.dumps(image_remotes)
    if video_remote:
        form_data["video_path"] = video_remote
    if len(video_remotes) > 1:
        form_data["video_paths"] = json.dumps(video_remotes)
    if video_url:
        form_data["video_url"] = video_url

    headers = {}
    if api_key:
        headers["X-API-Key"] = api_key

    r = session.post(f"{tunnel_url}/wangp/render", data=form_data, headers=headers, timeout=30)
    if r.status_code != 200:
        print(f"ERROR enqueueing render ({r.status_code}): {r.text}", file=sys.stderr)
        return 1

    res = r.json()
    job_id = res["job_id"]
    print(f"[QUEUED] job_id={job_id} | queue_size={res.get('queue_size')} | model={args.model} | mode={args.mode}")

    if args.no_wait:
        return 0

    out_path = Path(args.out) if args.out else None
    return wait_sse_and_download(session, tunnel_url, api_key, job_id, out_path, use_proxy)


if __name__ == "__main__":
    raise SystemExit(main())
