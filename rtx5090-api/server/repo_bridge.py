#!/usr/bin/env python3
"""
repo-bridge: GitHub-repo <-> RTX 5090 server job bridge (stdlib only).

An agent that can only reach GitHub commits a job file to `inbox/<id>.json`.
GitHub fires a push webhook at this service (near-instant); the bridge pulls
the repo, validates the job, runs it against the local WanGP queue API,
and commits the result to `outbox/<id>.json` (plus an instant "queued" ack).
Rendered videos are uploaded as GitHub Release assets (tag `job-<id>`).

Security: HMAC-verified webhook, strict job schema/whitelist, no arbitrary
shell execution. Only job types: render, status, assets_list.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import ssl
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path(os.environ.get("BRIDGE_HOME", "/root/repo-bridge"))
REPO = os.environ.get("BRIDGE_REPO", "paymanshafayan/Publish-Studio")
# Explicit allowlist: never execute jobs from arbitrary branches.
BRANCHES = tuple(dict.fromkeys(b.strip() for b in os.environ.get(
    "BRIDGE_BRANCHES", os.environ.get("BRIDGE_BRANCH", "main")
).split(",") if b.strip()))
if not BRANCHES:
    raise ValueError("at least one bridge branch is required")
_context = threading.local()


def set_branch(branch: str) -> None:
    if branch not in BRANCHES:
        raise ValueError("branch not allowed")
    _context.branch = branch


def branch() -> str:
    return _context.branch


def repo_dir() -> Path:
    # Preserve the existing clone for the legacy main-only installation.
    if branch() == "main":
        return BASE / "repo"
    return BASE / ("repo-" + hashlib.sha256(branch().encode()).hexdigest()[:24])
APP_ID = os.environ["BRIDGE_APP_ID"]
PEM = os.environ.get("BRIDGE_PEM", str(BASE / "app.pem"))
SECRET = os.environ["BRIDGE_WEBHOOK_SECRET"].encode()
API_KEY = os.environ["FREEVIDEO_API_KEY"]
API_BASE = os.environ.get("BRIDGE_API_BASE", "https://127.0.0.1")
PORT = int(os.environ.get("BRIDGE_PORT", "8788"))
POLL_SECONDS = int(os.environ.get("BRIDGE_POLL_SECONDS", "20"))

JOB_ID_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
INSECURE = ssl.create_default_context()
INSECURE.check_hostname = False
INSECURE.verify_mode = ssl.CERT_NONE

git_lock = threading.Lock()
seen: set[tuple[str, str]] = set()
seen_lock = threading.Lock()
_token = {"value": "", "exp": 0.0}
_last_head: dict[str, str] = {}


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ---------------------------------------------------------------- GitHub auth
def _b64u(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _app_jwt() -> str:
    now = int(time.time())
    head = _b64u(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    body = _b64u(json.dumps({"iat": now - 60, "exp": now + 540, "iss": APP_ID}).encode())
    signing = f"{head}.{body}".encode()
    sig = subprocess.run(
        ["openssl", "dgst", "-sha256", "-sign", PEM], input=signing, capture_output=True, check=True
    ).stdout
    return f"{head}.{body}.{_b64u(sig)}"


def _gh(method: str, url: str, token: str, data: bytes | None = None, ctype: str = "application/json"):
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    if data is not None:
        req.add_header("Content-Type", ctype)
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
        return json.loads(body) if body else {}


def get_token() -> str:
    if _token["value"] and time.time() < _token["exp"]:
        return _token["value"]
    jwt_tok = _app_jwt()
    inst = _gh("GET", f"https://api.github.com/repos/{REPO}/installation", jwt_tok)
    res = _gh("POST", f"https://api.github.com/app/installations/{inst['id']}/access_tokens", jwt_tok, b"{}")
    _token["value"] = res["token"]
    _token["exp"] = time.time() + 50 * 60
    return _token["value"]


# --------------------------------------------------------------------- git ops
def git(*args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(repo_dir()), *args], capture_output=True, text=True, timeout=120)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:2])} failed: {r.stderr.strip()[:300]}")
    return r.stdout.strip()


def _set_remote() -> None:
    url = f"https://x-access-token:{get_token()}@github.com/{REPO}.git"
    git("remote", "set-url", "origin", url)


def ensure_clone() -> None:
    BASE.mkdir(parents=True, exist_ok=True)
    if not (repo_dir() / ".git").exists():
        url = f"https://x-access-token:{get_token()}@github.com/{REPO}.git"
        subprocess.run(["git", "clone", "--depth", "50", "-b", branch(), url, str(repo_dir())], check=True, timeout=300)
    git("config", "user.name", "rtx5090-bridge")
    git("config", "user.email", "rtx5090-bridge@users.noreply.github.com")


def pull() -> None:
    _set_remote()
    git("fetch", "--depth", "50", "origin", branch())
    git("reset", "--hard", f"origin/{branch()}")


def commit_push(paths: list[str], message: str) -> None:
    for attempt in range(4):
        git("add", *paths)
        if not git("status", "--porcelain", "--", *paths):
            return
        git("commit", "-m", message)
        try:
            _set_remote()
            git("push", "origin", f"HEAD:{branch()}")
            return
        except RuntimeError as exc:
            log(f"push retry {attempt + 1}: {exc}")
            _set_remote()
            git("fetch", "--depth", "50", "origin", branch())
            git("rebase", f"origin/{branch()}", check=False)
    raise RuntimeError("push failed after retries")


def write_outbox(job_id: str, payload: dict) -> None:
    payload = {"job_id": job_id, "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **payload}
    with git_lock:
        out = repo_dir() / "outbox"
        out.mkdir(exist_ok=True)
        (out / f"{job_id}.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        commit_push([f"outbox/{job_id}.json"], f"bridge: {job_id} -> {payload.get('status')}")
    log(f"outbox {job_id}: {payload.get('status')}")


# ------------------------------------------------------------------- local API
def api(method: str, path: str, form: dict | None = None):
    data = urllib.parse.urlencode(form).encode() if form is not None else None
    req = urllib.request.Request(f"{API_BASE}{path}", data=data, method=method)
    req.add_header("X-API-Key", API_KEY)
    with urllib.request.urlopen(req, timeout=30, context=INSECURE) as r:
        return json.loads(r.read())


def wait_done(render_job_id: str) -> dict:
    req = urllib.request.Request(f"{API_BASE}/wangp/events/{render_job_id}")
    req.add_header("X-API-Key", API_KEY)
    req.add_header("Accept", "text/event-stream")
    event = "message"
    with urllib.request.urlopen(req, timeout=3600, context=INSECURE) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:") and event == "done":
                return json.loads(line[5:].strip())
    raise RuntimeError("SSE closed before done event")


def upload_release(job_id: str, file_path: str) -> dict:
    token = get_token()
    tag = f"job-{job_id}"
    rel = _gh(
        "POST",
        f"https://api.github.com/repos/{REPO}/releases",
        token,
        json.dumps({"tag_name": tag, "name": tag, "target_commitish": branch(), "body": "rtx5090-bridge render output"}).encode(),
    )
    name = f"{job_id}.mp4"
    up = subprocess.run(
        [
            "curl", "-sS", "-X", "POST", "-H", f"Authorization: Bearer {token}",
            "-H", "Content-Type: video/mp4", "--data-binary", f"@{file_path}",
            f"https://uploads.github.com/repos/{REPO}/releases/{rel['id']}/assets?name={name}",
        ],
        capture_output=True, text=True, timeout=900,
    )
    asset = json.loads(up.stdout)
    if "browser_download_url" not in asset:
        raise RuntimeError(f"release upload failed: {up.stdout[:200]}")
    return {"release_url": rel["html_url"], "download_url": asset["browser_download_url"]}


# ------------------------------------------------------------------------ jobs
RENDER_FIELDS = {
    "mode": {"i2v", "v2v"},
    "model": {"ltx-2.5", "minimax-h3"},
    "v2v_type": {"swap", "continue", "control"},
}


MAX_IMAGE_REFS = 4
MAX_REF_VIDEOS = 3


def collect_references(job: dict) -> tuple[list[str], list[str]]:
    """Ordered reference images and videos from any accepted job spelling."""
    images: list[str] = []
    for key in ("image", "image_ref", "image_start"):
        val = job.get(key)
        if isinstance(val, str) and val.strip():
            images.append(val.strip())
            break
    for key in ("images", "image_refs"):
        val = job.get(key)
        if isinstance(val, list):
            images.extend(str(v).strip() for v in val if str(v).strip())
            break

    videos: list[str] = []
    for key in ("video", "video_guide"):
        val = job.get(key)
        if isinstance(val, str) and val.strip():
            videos.append(val.strip())
            break
    for key in ("videos", "video_guides", "reference_videos"):
        val = job.get(key)
        if isinstance(val, list):
            videos.extend(str(v).strip() for v in val if str(v).strip())
            break

    images = list(dict.fromkeys(images))
    videos = list(dict.fromkeys(videos))
    if len(images) > MAX_IMAGE_REFS:
        raise ValueError(f"at most {MAX_IMAGE_REFS} reference images are allowed (got {len(images)})")
    if len(videos) > MAX_REF_VIDEOS:
        raise ValueError(f"at most {MAX_REF_VIDEOS} reference videos are allowed (got {len(videos)})")
    return images, videos


def run_render(job_id: str, job: dict, t0: float) -> None:
    mode = job.get("mode")
    model = job.get("model", "ltx-2.5")
    v2v_type = job.get("v2v_type", "swap")
    if mode not in RENDER_FIELDS["mode"] or model not in RENDER_FIELDS["model"] or v2v_type not in RENDER_FIELDS["v2v_type"]:
        raise ValueError("invalid mode/model/v2v_type")
    prompt = job.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt required")
    form = {
        "mode": mode, "model": model, "v2v_type": v2v_type, "prompt": prompt,
        "resolution": str(job.get("resolution", "704x1280")),
        "audio": "false" if job.get("audio") is False else "true",
    }
    for src, dst in (("length", "video_length"), ("steps", "steps"), ("strength", "strength")):
        if job.get(src) is not None:
            form[dst] = str(job[src])

    images, videos = collect_references(job)
    if images:
        form["image_path"] = images[0]
        if len(images) > 1:
            form["image_paths"] = json.dumps(images)
    if videos:
        form["video_path"] = videos[0]
        if len(videos) > 1:
            form["video_paths"] = json.dumps(videos)
    if job.get("video_url"):
        form["video_url"] = str(job["video_url"])
    res = api("POST", "/wangp/render", form)
    rid = res["job_id"]
    ack = {"status": "queued", "render_job_id": rid, "queue_size": res.get("queue_size"),
           "ack_seconds": round(time.time() - t0, 2)}
    if len(images) > 1 or len(videos) > 1:
        ack["references"] = {"images": len(images), "videos": len(videos)}
    write_outbox(job_id, ack)
    done = wait_done(rid)
    if done.get("status") != "completed":
        write_outbox(job_id, {"status": "failed", "render_job_id": rid, "error": str(done.get("error"))})
        return
    path = done["download_path"]
    sha = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    rel = upload_release(job_id, path)
    write_outbox(job_id, {"status": "completed", "render_job_id": rid,
                          "render_seconds": done.get("elapsed_seconds"), "size_bytes": done.get("size_bytes"),
                          "sha256": sha, "total_seconds": round(time.time() - t0, 2), **rel})


def sh(cmd: list[str]) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip()


def run_status(job_id: str) -> None:
    units = ["wangp", "freevideo-api", "cloudflared-wangp-web", "cloudflared-wangp-mcp", "cloudflared-tunnel", "repo-bridge"]
    tunnels = {}
    for u in ("cloudflared-wangp-web", "cloudflared-wangp-mcp", "cloudflared-tunnel"):
        out = sh(["bash", "-c", f"journalctl -u {u} --no-pager | grep -oE 'https://[a-z0-9-]+\\.trycloudflare\\.com' | tail -1"])
        tunnels[u] = out
    write_outbox(job_id, {
        "status": "completed",
        "services": {u: sh(["systemctl", "is-active", u]) for u in units},
        "tunnels": tunnels,
        "gpu": sh(["nvidia-smi", "--query-gpu=name,memory.used,memory.total,utilization.gpu", "--format=csv,noheader"]),
    })


def run_assets_list(job_id: str, job: dict) -> None:
    root = Path("/root/Assets")
    sub = str(job.get("path", "")).replace("assets://", "").strip("/")
    target = (root / sub).resolve()
    if root.resolve() not in [target, *target.parents]:
        raise ValueError("path outside Assets")
    entries = []
    for p in sorted(target.rglob("*")):
        if p.is_file():
            entries.append(f"assets://{p.relative_to(root).as_posix()}")
        if len(entries) >= 400:
            break
    write_outbox(job_id, {"status": "completed", "count": len(entries), "files": entries})


def handle_job(job_id: str, job_text: str, t0: float, job_branch: str) -> None:
    set_branch(job_branch)
    try:
        job = json.loads(job_text)
        kind = job.get("type")
        if kind == "render":
            run_render(job_id, job, t0)
        elif kind == "status":
            run_status(job_id)
        elif kind == "assets_list":
            run_assets_list(job_id, job)
        else:
            raise ValueError(f"unknown job type: {kind!r}")
    except Exception as exc:  # report every failure to the agent
        log(f"job {job_id} failed: {exc}")
        try:
            write_outbox(job_id, {"status": "failed", "error": str(exc)[:500]})
        except Exception as exc2:
            log(f"could not write failure outbox: {exc2}")


def sync() -> None:
    t0 = time.time()
    with git_lock:
        pull()
        inbox = repo_dir() / "inbox"
        pending = []
        if inbox.exists():
            for f in sorted(inbox.glob("*.json")):
                jid = f.stem
                if not JOB_ID_RE.match(jid) or (repo_dir() / "outbox" / f"{jid}.json").exists():
                    continue
                with seen_lock:
                    if (branch(), jid) in seen:
                        continue
                    seen.add((branch(), jid))
                pending.append((jid, f.read_text(encoding="utf-8")))
    for jid, job_text in pending:
        log(f"job {jid} picked up ({time.time() - t0:.2f}s after sync start)")
        threading.Thread(target=handle_job, args=(jid, job_text, t0, branch()), daemon=True).start()


def safe_sync(job_branch: str) -> bool:
    set_branch(job_branch)
    try:
        sync()
        return True
    except Exception as exc:
        log(f"sync error: {exc}")
        return False


def poll_loop() -> None:
    while True:
        time.sleep(POLL_SECONDS)
        for job_branch in BRANCHES:
            set_branch(job_branch)
            try:
                with git_lock:
                    _set_remote()
                    refs = git("ls-remote", "origin", f"refs/heads/{job_branch}").split()
                    if not refs:
                        raise RuntimeError(f"branch not found: {job_branch}")
                    head = refs[0]
                if head != _last_head.get(job_branch):
                    if safe_sync(job_branch):
                        _last_head[job_branch] = head
            except Exception as exc:
                log(f"poll error for {job_branch}: {exc}")


# ------------------------------------------------------------------ webhook srv
class Hook(BaseHTTPRequestHandler):
    def log_message(self, *a):  # silence default logging
        pass

    def _reply(self, code: int, text: str = "ok") -> None:
        self.send_response(code)
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text.encode())

    def do_GET(self):
        self._reply(200 if self.path == "/health" else 404)

    def do_POST(self):
        if self.path != "/hook":
            return self._reply(404)
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        expected = "sha256=" + hmac.new(SECRET, body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, self.headers.get("X-Hub-Signature-256", "")):
            return self._reply(401, "bad signature")
        event = self.headers.get("X-GitHub-Event")
        if event == "push":
            payload = json.loads(body)
            if payload.get("repository", {}).get("full_name") != REPO:
                return self._reply(200)
            ref = payload.get("ref", "")
            for job_branch in BRANCHES:
                if ref == f"refs/heads/{job_branch}":
                    threading.Thread(target=safe_sync, args=(job_branch,), daemon=True).start()
                    break
        self._reply(200)


def main() -> None:
    for job_branch in BRANCHES:
        set_branch(job_branch)
        ensure_clone()
        safe_sync(job_branch)
    threading.Thread(target=poll_loop, daemon=True).start()
    log(f"repo-bridge listening on :{PORT} for {REPO}@{','.join(BRANCHES)}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Hook).serve_forever()


if __name__ == "__main__":
    main()
