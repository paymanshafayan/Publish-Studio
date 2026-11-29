"""
Local stdio <-> Streamable HTTP MCP connector for WanGP MCP Server v2.1 on RTX 5090.
Automatically uses system proxy (PySocks) and refreshes the Cloudflare Quick Tunnel URL
via SSH if the cached tunnel URL is unreachable after a server reboot.
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import Optional

import requests

CONFIG_PATH = Path(__file__).resolve().parent / ".wangp_mcp_config.json"


def load_cfg() -> dict:
    if CONFIG_PATH.is_file():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return {
        "mcp_url": "",
        "ssh_host": "root@194.93.48.125",
        "ssh_key": r"C:\Users\payman\.ssh\id_ed25519",
    }


def refresh_tunnel_url(cfg: dict) -> Optional[str]:
    try:
        r = subprocess.run(
            [
                "ssh",
                "-i", cfg.get("ssh_key", r"C:\Users\payman\.ssh\id_ed25519"),
                "-o", "BatchMode=yes",
                "-o", "ConnectTimeout=8",
                cfg.get("ssh_host", "root@194.93.48.125"),
                "grep -oE 'https://[a-zA-Z0-9-]+\\.trycloudflare\\.com' /var/log/cloudflared-wangp-mcp.log | head -n 1",
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=15,
        )
        base = r.stdout.strip().splitlines()[-1].strip() if r.stdout.strip() else ""
        if base.startswith("https://"):
            new_url = base.rstrip("/") + "/mcp"
            cfg["mcp_url"] = new_url
            CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
            return new_url
    except Exception:
        pass
    return None


def parse_sse_or_json(resp: requests.Response) -> list[dict]:
    ctype = (resp.headers.get("Content-Type") or "").lower()
    text = resp.text.strip()
    if not text:
        return []
    if "text/event-stream" in ctype or text.startswith("event:") or text.startswith("data:"):
        msgs = []
        for line in text.splitlines():
            if line.startswith("data:"):
                payload = line[5:].strip()
                if payload:
                    try:
                        msgs.append(json.loads(payload))
                    except json.JSONDecodeError:
                        pass
        return msgs
    return [resp.json()]


def main() -> None:
    cfg = load_cfg()
    mcp_url = cfg.get("mcp_url", "")
    session = requests.Session()
    session.trust_env = True
    mcp_session_id: Optional[str] = None

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue

        headers = {
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
        }
        if mcp_session_id:
            headers["Mcp-Session-Id"] = mcp_session_id

        resp = None
        for attempt in range(2):
            try:
                if not mcp_url:
                    raise requests.RequestException("Empty MCP URL")
                resp = session.post(mcp_url, headers=headers, json=msg, timeout=(15, 300))
                if resp.status_code in (404, 502, 503, 530) and attempt == 0:
                    new_url = refresh_tunnel_url(cfg)
                    if new_url:
                        mcp_url = new_url
                        mcp_session_id = None
                        headers.pop("Mcp-Session-Id", None)
                        continue
                break
            except requests.RequestException:
                if attempt == 0:
                    new_url = refresh_tunnel_url(cfg)
                    if new_url:
                        mcp_url = new_url
                        mcp_session_id = None
                        headers.pop("Mcp-Session-Id", None)
                        continue
                if "id" in msg:
                    err = {
                        "jsonrpc": "2.0",
                        "id": msg["id"],
                        "error": {"code": -32000, "message": "WanGP MCP unreachable"},
                    }
                    sys.stdout.write(json.dumps(err) + "\n")
                    sys.stdout.flush()
                resp = None
                break

        if resp is None:
            continue
        sid = resp.headers.get("Mcp-Session-Id")
        if sid:
            mcp_session_id = sid
        for out_msg in parse_sse_or_json(resp):
            sys.stdout.write(json.dumps(out_msg) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
