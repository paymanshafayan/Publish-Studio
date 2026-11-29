#!/usr/bin/env python3
"""
Smart file uploader for the RTX 5090 server (freevideo-api + cloudflared-tunnel).

Steps:
1. Queries the server via SSH to verify `cloudflared-tunnel` and `freevideo-api` are active
   and extracts the live `trycloudflare.com` URL.
2. Verifies `/health` over the live tunnel (auto-detecting local SOCKS5 proxy `127.0.0.1:10808`
   vs direct connection).
3. Accepts `--file` (or prompts interactively if omitted) and uploads via `rtx5090_api_client.py`
   to `/tmp/<filename>` (or `--remote-path`).
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

import requests

SERVER_HOST = os.environ.get("RTX5090_SSH_HOST", "root@194.93.48.125")
LOCAL_PROXY = os.environ.get("RTX5090_PROXY", "socks5h://127.0.0.1:10808")
CLIENT_SCRIPT = Path(__file__).resolve().parent / "rtx5090_api_client.py"


def get_live_tunnel_url() -> str:
    """Fetch the current active trycloudflare.com URL from the server via SSH."""
    cmd = [
        "ssh",
        "-o",
        "ConnectTimeout=10",
        SERVER_HOST,
        (
            "systemctl is-active cloudflared-tunnel freevideo-api; "
            "journalctl -u cloudflared-tunnel --no-pager | "
            "grep -oE 'https://[a-z0-9-]+\\.trycloudflare\\.com' | tail -n 1"
        ),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    if res.returncode != 0:
        raise RuntimeError(
            f"SSH check failed (code {res.returncode}): {res.stderr.strip() or res.stdout.strip()}"
        )

    lines = [line.strip() for line in res.stdout.splitlines() if line.strip()]
    if len(lines) < 3 or lines[0] != "active" or lines[1] != "active":
        raise RuntimeError(f"Required services not active on server: {lines}")

    url = lines[-1]
    if not re.match(r"^https://[a-z0-9-]+\.trycloudflare\.com$", url):
        raise RuntimeError(f"Invalid tunnel URL returned: {url}")
    return url


def detect_proxy_mode(base_url: str) -> bool:
    """Return True if local SOCKS5 proxy reaches /health, False if direct works."""
    health_url = f"{base_url}/health"
    try:
        r = requests.get(
            health_url,
            proxies={"http": LOCAL_PROXY, "https": LOCAL_PROXY},
            timeout=12,
        )
        if r.status_code < 500:
            return True
    except Exception:
        pass

    try:
        r = requests.get(health_url, timeout=12)
        if r.status_code < 500:
            return False
        raise RuntimeError(f"HTTP {r.status_code} checking {health_url}")
    except Exception as exc:
        raise RuntimeError(f"Cannot reach tunnel {health_url} (proxy or direct): {exc}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check live Cloudflare tunnel URL on RTX 5090 server and upload a file."
    )
    parser.add_argument("--file", "-f", help="Local file path to upload")
    parser.add_argument(
        "--remote-path",
        "-r",
        help="Remote destination path (default: /tmp/<filename>)",
    )
    args = parser.parse_args()

    print("[1/3] Checking active Cloudflare tunnel on server...")
    tunnel_url = get_live_tunnel_url()
    print(f"      Live tunnel URL: {tunnel_url}")

    use_proxy = detect_proxy_mode(tunnel_url)
    print(f"      Tunnel health OK (use_proxy={use_proxy})")

    local_path_str = args.file
    if not local_path_str:
        local_path_str = input("[2/3] Enter local file path to upload: ").strip().strip('"')
    else:
        local_path_str = local_path_str.strip().strip('"')

    local_path = Path(local_path_str)
    if not local_path.is_file():
        print(f"ERROR: Local file not found: {local_path}", file=sys.stderr)
        return 1

    remote_path = args.remote_path or f"/tmp/{local_path.name}"
    print(f"[3/3] Uploading {local_path} -> {remote_path} ...")

    upload_cmd = [
        sys.executable,
        str(CLIENT_SCRIPT),
        "--base-url",
        tunnel_url,
        "--upload-file",
        str(local_path),
        "--remote-path",
        remote_path,
    ]
    if use_proxy:
        upload_cmd.append("--use-proxy")

    res = subprocess.run(upload_cmd)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
