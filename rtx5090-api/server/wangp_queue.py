import asyncio
import json
import os
import queue
import shutil
import subprocess
import threading
import time
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile

import reference_support as refs
from fastapi.responses import StreamingResponse

API_KEY = os.environ.get("FREEVIDEO_API_KEY", "").strip()
JOBS_ROOT = Path(os.environ.get("FREEVIDEO_JOBS_ROOT", "/root/freevideo-api-jobs"))
WANGP_MCP_URL = os.environ.get("WANGP_MCP_URL", "http://127.0.0.1:7866/mcp")
WANGP_OUTPUTS = Path("/root/WanGP/outputs")
ASSETS_ROOT = Path(os.environ.get("BAZINO_ASSETS_ROOT", "/root/Assets"))
TMP_DIR = Path("/tmp")

router = APIRouter(prefix="/wangp", tags=["wangp-queue"])


def verify_key(
    x_api_key: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
):
    if not API_KEY:
        return
    token = x_api_key
    if not token and authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    if token != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


_job_queue: "queue.Queue[str]" = queue.Queue()
_jobs_lock = threading.Lock()
_jobs: Dict[str, Dict[str, Any]] = {}
_events: Dict[str, threading.Event] = {}
_current_job_id: Optional[str] = None


def _save_job(job_id: str, data: Dict[str, Any]) -> None:
    with _jobs_lock:
        _jobs[job_id] = data
    jdir = JOBS_ROOT / job_id
    jdir.mkdir(parents=True, exist_ok=True)
    (jdir / "status.json").write_text(json.dumps(data, indent=2), encoding="utf-8")


def _get_job(job_id: str) -> Optional[Dict[str, Any]]:
    with _jobs_lock:
        if job_id in _jobs:
            return dict(_jobs[job_id])
    p = JOBS_ROOT / job_id / "status.json"
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    return None


def _mcp_call(tool_name: str, arguments: Dict[str, Any], timeout: int = 45) -> Dict[str, Any]:
    payload = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }).encode("utf-8")
    req = urllib.request.Request(
        WANGP_MCP_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        txt = resp.read().decode("utf-8")
        for line in txt.splitlines():
            if line.startswith("data: "):
                data = json.loads(line[6:])
                break
        else:
            data = json.loads(txt)
    if "error" in data:
        raise RuntimeError(f"MCP error: {data['error']}")
    res = data.get("result") or {}
    if res.get("isError"):
        raise RuntimeError(f"MCP tool error: {res}")
    return res.get("structuredContent") or res


def _fire_webhook(url: str, payload: Dict[str, Any]) -> None:
    if not url:
        return
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=15).read()
    except Exception:
        pass


def _build_wangp_settings(job: Dict[str, Any]) -> Dict[str, Any]:
    mode = job["mode"].lower()
    model = job["model"].lower()
    v2v_type = (job.get("v2v_type") or "swap").lower()
    prompt = job["prompt"]
    res = job.get("resolution") or "704x1280"
    image_path = job.get("image_path")
    video_path = job.get("video_path")
    audio = job.get("audio", True)
    out_name = job["job_id"]

    # Multi-reference path: any job that carries more than one image reference,
    # or an image together with a reference video, is built by reference_support
    # so the model limits stay in one place.
    ref_images = job.get("image_paths") or ([image_path] if image_path else [])
    ref_videos = job.get("video_paths") or []
    extra_refs = len(ref_images) > 1 or (ref_images and ref_videos)

    if extra_refs:
        settings = _build_multi_ref_settings(
            job, mode, model, prompt, res, ref_images, ref_videos, out_name
        )
        if settings is not None:
            return settings

    if model in ("ltx-2.5", "ltx25", "ltx2_25_22b_distilled"):
        settings: Dict[str, Any] = {
            "model_type": "ltx2_25_22B_distilled",
            "prompt": prompt,
            "resolution": res,
            "num_inference_steps": int(job.get("steps") or 8),
            "audio_prompt_type": "" if audio else "no_audio",
            "output_filename": out_name,
        }
        if job.get("video_length"):
            settings["video_length"] = int(job["video_length"])
        else:
            settings["video_length"] = 121 if mode == "i2v" else 81

        if mode == "i2v":
            if not image_path:
                raise ValueError("I2V requires image")
            settings["image_start"] = image_path
            settings["image_prompt_type"] = "S"
        elif mode == "v2v":
            if not video_path:
                raise ValueError("V2V requires video")
            if v2v_type == "continue":
                settings["video_source"] = video_path
                settings["video_prompt_type"] = "CI" if image_path else "C"
                if image_path:
                    settings["image_refs"] = [image_path]
            else:
                settings["video_guide"] = video_path
                settings["video_prompt_type"] = "VPI" if image_path else "VP"
                if image_path:
                    settings["image_refs"] = [image_path]
                settings["input_video_strength"] = float(job.get("strength") or 0.9)
        else:
            raise ValueError(f"Unsupported mode: {mode}")
        return settings

    if model in ("minimax-h3", "minimax_h3", "h3"):
        if mode == "i2v":
            if not image_path:
                raise ValueError("MiniMax-H3 I2V requires image")
            settings = {
                "model_type": "minimax_h3_ref2va_pruned",
                "image_refs": [image_path],
                "prompt": prompt,
                "resolution": res,
                "video_length": int(job.get("steps_frames") or job.get("video_length") or 121),
                "output_filename": out_name,
            }
            if job.get("steps"):
                settings["num_inference_steps"] = int(job["steps"])
            return settings
        elif mode == "v2v":
            if not video_path or not image_path:
                raise ValueError("MiniMax-H3 V2V requires both video and image")
            settings = {
                "template": "swap_video/Viggle Remake Swap",
                "video_guide": video_path,
                "image_refs": [image_path],
                "resolution": res,
                "video_length": int(job.get("video_length") or 243),
                "prompt": prompt,
                "output_filename": out_name,
            }
            if job.get("steps"):
                settings["num_inference_steps"] = int(job["steps"])
            return settings
        else:
            raise ValueError(f"Unsupported mode: {mode}")

    raise ValueError(f"Unsupported model: {model}. Use 'ltx-2.5' or 'minimax-h3'.")


def _build_multi_ref_settings(
    job: Dict[str, Any],
    mode: str,
    model: str,
    prompt: str,
    res: str,
    images: List[str],
    videos: List[str],
    out_name: str,
) -> Optional[Dict[str, Any]]:
    """Build settings for 2-4 image references and/or image+video references.

    Returns ``None`` when the request turns out to be a plain single-image job
    that the legacy branches already handle correctly.

    Raises ``HTTPException(400)`` with the precise reason when the selected
    model cannot express the requested combination — better an explicit error
    than a silent downgrade to one reference.
    """
    alias = {"ltx25": "ltx-2.5", "ltx2_25_22b_distilled": "ltx-2.5",
             "minimax_h3": "minimax-h3", "h3": "minimax-h3"}
    canon = alias.get(model, model)

    try:
        plan = refs.validate(
            canon,
            mode,
            images,
            videos,
            background_first=bool(job.get("background_first")),
        )
    except refs.RefError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if plan["variant"] in ("distilled-single",):
        return None

    bridge_note = refs.references_prompt_block(plan["images"], plan["videos"])
    full_prompt = f"{bridge_note}\n\n{prompt}".strip() if bridge_note else prompt

    settings: Dict[str, Any] = {
        "prompt": full_prompt,
        "resolution": res,
        "output_filename": out_name,
    }
    if job.get("steps"):
        settings["num_inference_steps"] = int(job["steps"])
    if job.get("video_length"):
        settings["video_length"] = int(job["video_length"])
    else:
        settings["video_length"] = 121 if mode == "i2v" else 243

    refs.apply(settings, plan, mode)
    settings.setdefault("num_inference_steps", int(job.get("steps") or 8))

    if job.get("audio") is False:
        settings.setdefault("audio_prompt_type", "no_audio")

    # Record how the job was resolved so outbox answers stay auditable.
    job["reference_plan"] = {
        "variant": plan["variant"],
        "checkpoint": plan["checkpoint"],
        "images": len(plan["images"]),
        "videos": len(plan["videos"]),
        "image_ref_mode": plan.get("image_ref_mode") or "",
    }
    return settings


def _worker_loop() -> None:
    global _current_job_id
    while True:
        job_id = _job_queue.get()
        job = _get_job(job_id)
        if not job:
            _job_queue.task_done()
            continue

        _current_job_id = job_id
        t0 = time.time()
        job["status"] = "running"
        job["started_at"] = t0
        _save_job(job_id, job)

        try:
            settings = _build_wangp_settings(job)
            gen_res = _mcp_call("wangp_generate", {"settings": settings, "wait": False}, timeout=45)
            wangp_job_id = gen_res.get("job_id")
            agent_ctx = gen_res.get("agent_context")
            job["wangp_job_id"] = wangp_job_id
            _save_job(job_id, job)

            # Wait locally over 127.0.0.1 (no Cloudflare timeout!)
            final_state: Dict[str, Any] = {}
            deadline = time.time() + 1800
            while time.time() < deadline:
                wait_res = _mcp_call(
                    "wangp_session",
                    {
                        "action": "wait_jobs",
                        "agent_context": agent_ctx,
                        "arguments": {"job_ids": [wangp_job_id], "mode": "all", "wait_s": 25},
                    },
                    timeout=35,
                )
                jobs_obj = wait_res.get("jobs") or []
                if isinstance(jobs_obj, list):
                    jstate = next((j for j in jobs_obj if isinstance(j, dict) and j.get("job_id") == wangp_job_id), {})
                elif isinstance(jobs_obj, dict):
                    jstate = jobs_obj.get(wangp_job_id) or {}
                else:
                    jstate = {}
                if jstate.get("done") or jstate.get("status") in ("completed", "failed", "canceled"):
                    final_state = jstate
                    break

            out_mp4 = WANGP_OUTPUTS / f"{job_id}.mp4"
            if not out_mp4.is_file():
                # Check result paths from WanGP
                result = final_state.get("result") or {}
                paths = result.get("paths") or result.get("files") or []
                for p in paths:
                    if isinstance(p, str) and p.endswith(".mp4") and Path(p).is_file():
                        out_mp4 = Path(p)
                        break

            if not out_mp4.is_file():
                err = final_state.get("error") or "Output MP4 not found after job completion"
                raise RuntimeError(str(err))

            tmp_mp4 = TMP_DIR / f"{job_id}.mp4"
            shutil.copyfile(out_mp4, tmp_mp4)

            job.update({
                "status": "completed",
                "output_path": str(out_mp4),
                "download_path": str(tmp_mp4),
                "size_bytes": tmp_mp4.stat().st_size,
                "elapsed_seconds": round(time.time() - t0, 2),
                "finished_at": time.time(),
            })
            _save_job(job_id, job)
        except Exception as exc:
            job.update({
                "status": "failed",
                "error": str(exc),
                "elapsed_seconds": round(time.time() - t0, 2),
                "finished_at": time.time(),
            })
            _save_job(job_id, job)
        finally:
            ev = _events.get(job_id)
            if ev:
                ev.set()
            _fire_webhook(job.get("webhook_url", ""), job)
            _current_job_id = None
            _job_queue.task_done()


threading.Thread(target=_worker_loop, daemon=True).start()


def _resolve_media_path(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    s = raw.strip()
    if s.startswith("assets://"):
        rel = s[len("assets://"):].lstrip("/\\")
        cand = (ASSETS_ROOT / rel).resolve()
    elif s.startswith("Assets/") or s.startswith("Assets\\") or s.startswith("assets/") or s.startswith("assets\\"):
        rel = s.split("/", 1)[1] if "/" in s else s.split("\\", 1)[1]
        cand = (ASSETS_ROOT / rel.replace("\\", "/")).resolve()
    elif s.startswith("/root/Assets/"):
        cand = Path(s).resolve()
    else:
        return s

    assets_base = ASSETS_ROOT.resolve()
    if not str(cand).startswith(str(assets_base)):
        raise HTTPException(status_code=400, detail=f"Invalid Assets path: {raw}")
    if not cand.is_file():
        raise HTTPException(status_code=404, detail=f"Asset file not found: {cand}")
    return str(cand)


def _canonical_model(model: str) -> str:
    return {"ltx25": "ltx-2.5", "ltx2_25_22b_distilled": "ltx-2.5",
            "minimax_h3": "minimax-h3", "h3": "minimax-h3"}.get(model.lower(), model.lower())


def _validate_reference_request(
    model: str, mode: str, images: List[str], videos: List[str]
) -> None:
    """Reject impossible reference combinations with a 400 at submit time."""
    if not images and not videos:
        return
    try:
        refs.validate(_canonical_model(model), mode.lower(), images, videos)
    except refs.RefError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _parse_ref_list(raw: Optional[str]) -> List[str]:
    """Accept a JSON array or a comma-separated string of reference paths."""
    if not raw or not str(raw).strip():
        return []
    text = str(raw).strip()
    if text.startswith("["):
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail=f"image_paths/video_paths is not valid JSON: {exc}")
        if not isinstance(data, list):
            raise HTTPException(status_code=400, detail="image_paths/video_paths must be a JSON array")
        return [str(item).strip() for item in data if str(item).strip()]
    return [part.strip() for part in text.split(",") if part.strip()]


def _download_video_url(url: str, dest_mp4: Path) -> str:
    yt_dlp = shutil.which("yt-dlp") or "/root/WanGP/venv/bin/yt-dlp"
    cmd = [
        yt_dlp,
        "--no-playlist",
        "--merge-output-format", "mp4",
        "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "-o", str(dest_mp4),
        url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if res.returncode != 0 or not dest_mp4.is_file():
        raise RuntimeError(f"yt-dlp failed for {url}: {res.stderr.strip() or res.stdout.strip()}")
    return str(dest_mp4)


@router.get("/capabilities", dependencies=[Depends(verify_key)])
async def get_capabilities():
    """What each model can accept in terms of reference images and videos."""
    return {
        "max_image_refs": refs.MAX_IMAGE_REFS,
        "max_reference_videos": refs.MAX_REF_VIDEOS,
        "accepted_job_fields": {
            "images": "list of up to 4 paths (alias: image_refs)",
            "image": "single path, legacy",
            "videos": "list of up to 3 paths (alias: video_guides)",
            "video": "single path, legacy",
            "video_url": "Instagram/web URL, downloaded server-side with yt-dlp",
        },
        "models": refs.describe(),
    }


@router.get("/assets", dependencies=[Depends(verify_key)])
async def list_assets():
    if not ASSETS_ROOT.is_dir():
        return {"assets_root": str(ASSETS_ROOT), "exists": False, "files": []}
    files = []
    for p in sorted(ASSETS_ROOT.rglob("*")):
        if p.is_file():
            rel = str(p.relative_to(ASSETS_ROOT)).replace("\\", "/")
            files.append({"asset_ref": f"assets://{rel}", "path": str(p), "size_bytes": p.stat().st_size})
    return {"assets_root": str(ASSETS_ROOT), "exists": True, "count": len(files), "files": files}


@router.post("/render", dependencies=[Depends(verify_key)])
async def enqueue_render(
    mode: str = Form(..., description="i2v or v2v"),
    model: str = Form("ltx-2.5", description="ltx-2.5 or minimax-h3"),
    prompt: str = Form(...),
    v2v_type: str = Form("swap", description="swap, continue, or control"),
    resolution: str = Form("704x1280"),
    video_length: Optional[int] = Form(default=None),
    steps: Optional[int] = Form(default=None),
    strength: Optional[float] = Form(default=None),
    audio: bool = Form(True),
    webhook_url: Optional[str] = Form(default=None),
    image_path: Optional[str] = Form(default=None),
    video_path: Optional[str] = Form(default=None),
    video_url: Optional[str] = Form(default=None),
    image_paths: Optional[str] = Form(default=None, description="JSON array or comma-separated list of 1-4 reference images"),
    video_paths: Optional[str] = Form(default=None, description="JSON array or comma-separated list of up to 3 reference videos"),
    background_first: bool = Form(False, description="LTX-2.5 MSR only: treat the first image as the background (KI) instead of a subject (I)"),
    image: Optional[UploadFile] = File(default=None),
    video: Optional[UploadFile] = File(default=None),
    images: Optional[List[UploadFile]] = File(default=None),
    videos: Optional[List[UploadFile]] = File(default=None),
):
    job_id = "wg_" + time.strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    job_dir = JOBS_ROOT / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    image_paths_out: List[str] = []

    # 1) multi-file uploads
    for idx, up in enumerate(images or [], start=1):
        ext = os.path.splitext(up.filename or "")[1] or ".jpg"
        saved = TMP_DIR / f"{job_id}_ref{idx}{ext}"
        saved.write_bytes(await up.read())
        image_paths_out.append(str(saved))

    # 2) a single uploaded file (legacy)
    if not image_paths_out and image is not None:
        ext = os.path.splitext(image.filename or "")[1] or ".jpg"
        saved_img = TMP_DIR / f"{job_id}_ref{ext}"
        saved_img.write_bytes(await image.read())
        image_path = str(saved_img)

    # 3) paths handed in as form fields
    if not image_paths_out:
        declared = _parse_ref_list(image_paths)
        if declared:
            image_paths_out = [_resolve_media_path(p) for p in declared]
        elif image_path:
            resolved = _resolve_media_path(image_path)
            image_path = resolved
            image_paths_out = [resolved] if resolved else []
    else:
        image_path = image_paths_out[0]

    video_paths_out: List[str] = []
    for idx, up in enumerate(videos or [], start=1):
        ext = os.path.splitext(up.filename or "")[1] or ".mp4"
        saved = TMP_DIR / f"{job_id}_refvid{idx}{ext}"
        saved.write_bytes(await up.read())
        video_paths_out.append(str(saved))

    if video is not None:
        ext = os.path.splitext(video.filename or "")[1] or ".mp4"
        saved_vid = TMP_DIR / f"{job_id}_src{ext}"
        saved_vid.write_bytes(await video.read())
        video_path = str(saved_vid)
    elif video_url:
        saved_vid = TMP_DIR / f"{job_id}_url.mp4"
        video_path = await asyncio.to_thread(_download_video_url, video_url.strip(), saved_vid)
    else:
        declared_videos = _parse_ref_list(video_paths)
        if declared_videos:
            video_paths_out.extend(_resolve_media_path(p) for p in declared_videos)
        video_path = _resolve_media_path(video_path)

    if video_path and video_path not in video_paths_out:
        video_paths_out.insert(0, video_path)

    # Fail fast: reject reference counts the model cannot express, before queueing.
    _validate_reference_request(model, mode, image_paths_out, video_paths_out)

    job_data: Dict[str, Any] = {
        "job_id": job_id,
        "status": "queued",
        "mode": mode.lower(),
        "model": model.lower(),
        "v2v_type": v2v_type.lower(),
        "prompt": prompt,
        "resolution": resolution,
        "video_length": video_length,
        "steps": steps,
        "strength": strength,
        "audio": audio,
        "webhook_url": webhook_url or "",
        "image_path": image_path,
        "image_paths": image_paths_out,
        "video_path": video_path,
        "video_paths": video_paths_out,
        "video_url": video_url or "",
        "background_first": bool(background_first),
        "created_at": time.time(),
    }
    _events[job_id] = threading.Event()
    _save_job(job_id, job_data)
    _job_queue.put(job_id)

    return {
        "job_id": job_id,
        "status": "queued",
        "queue_size": _job_queue.qsize(),
        "image_path": image_path,
        "image_paths": image_paths_out,
        "video_path": video_path,
        "video_paths": video_paths_out,
        "events_url": f"/wangp/events/{job_id}",
        "status_url": f"/wangp/jobs/{job_id}",
    }


@router.get("/queue", dependencies=[Depends(verify_key)])
async def get_queue():
    with _jobs_lock:
        all_jobs = list(_jobs.values())
    all_jobs.sort(key=lambda x: x.get("created_at", 0), reverse=True)
    return {
        "current_job_id": _current_job_id,
        "pending_count": _job_queue.qsize(),
        "recent_jobs": all_jobs[:20],
    }


@router.get("/jobs/{job_id}", dependencies=[Depends(verify_key)])
async def get_job_status(job_id: str):
    job = _get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/events/{job_id}", dependencies=[Depends(verify_key)])
async def stream_job_events(job_id: str):
    job = _get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    async def event_gen():
        ev = _events.get(job_id)
        while True:
            cur = _get_job(job_id)
            if cur and cur.get("status") in ("completed", "failed"):
                yield f"event: done\ndata: {json.dumps(cur)}\n\n"
                return
            yield f"event: status\ndata: {json.dumps({'job_id': job_id, 'status': cur.get('status') if cur else 'unknown'})}\n\n"
            if ev:
                await asyncio.to_thread(ev.wait, 10)
            else:
                await asyncio.sleep(5)
            if ev and ev.is_set():
                cur = _get_job(job_id)
                yield f"event: done\ndata: {json.dumps(cur)}\n\n"
                return

    return StreamingResponse(event_gen(), media_type="text/event-stream")
