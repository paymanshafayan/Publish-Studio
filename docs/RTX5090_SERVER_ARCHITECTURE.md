# سند جامع معماری و بازیابی سرور RTX 5090 (`WanGP + MCP + Gradio + File API`)

> **هدف سند:** مرجع کامل پیکربندی سخت‌افزاری، نرم‌افزاری، سرویس‌های `systemd`، تونل‌های `Cloudflare`، مدل‌ها و اسکریپت‌های کلاینت ویندوز، به‌طوری‌که در صورت از دست رفتن سرور یا نصب مجدد سیستم‌عامل، بتوان کل محیط را دقیقاً از صفر بازسازی کرد.
> **مسیر سند:** `C:\projects\Antigravity Bazino\Publish-Studio\RTX5090_SERVER_ARCHITECTURE.md`
> **تاریخ ثبت و راستی‌آزمایی زنده:** `2026-11-29`

---

## ۱. مشخصات پایه سرور و سخت‌افزار

| پارامتر | مقدار واقعی ثبت‌شده |
| :--- | :--- |
| **آدرس IP عمومی / SSH** | `194.93.48.125` (کاربر `root`، کلید SSH در ویندوز) |
| **سیستم‌عامل و کرنل** | `Ubuntu 24.04.5 LTS` — کرنل `6.8.0-139-generic` |
| **کارت گرافیک (GPU)** | `NVIDIA GeForce RTX 5090` — `32,607 MiB` VRAM — درایور `615.71.09` |
| **حافظه رم (RAM)** | `85 GiB` |
| **دیسک (`/dev/vda1`)** | `145 GB` کل فضا (با مدل‌های فعلی حدود `139 GB` مصرف‌شده / `6.2 GB` آزاد) |
| **پایتون محیط مجازی** | `/root/WanGP/venv/bin/python` (`Python 3.12.3`) |
| **مخزن اصلی WanGP** | `/root/WanGP` (گیت کامیت: `f1fcb1e` — `added sol3, Ming Image 0.2, SparseGP`) |

---

## ۲. توپولوژی شبکه و سرویس‌ها

```text
[Windows Local (Antigravity / Browser)]
   │
   ├──► (MCP) wangp_mcp_connector.py ──► Cloudflare Tunnel (cloudflared-wangp-mcp) ──► 127.0.0.1:7866/mcp
   │
   ├──► (Web UI / Gradio API) Browser ───► Cloudflare Tunnel (cloudflared-wangp-web) ──► 127.0.0.1:7860
   │                                                                                        ▲
   │                                                                     [wangp.service --mcp-webui --auth]
   │
   └──► (File Transfer) upload_to_server.py / rtx5090_api_client.py
           │ (with SOCKS5 127.0.0.1:10808)
           └──► Cloudflare Tunnel (cloudflared-tunnel) ──► https://127.0.0.1:443 [freevideo-api.service]
```

### سرویس‌های فعال `systemd`
1. **`wangp.service`**: اجرای یکپارچه `WanGP` (`Gradio Web/API` روی `7860` + `MCP Server v2.1` روی `7866` با دسترسی خواندن فایل‌سیستم و قفل لاگین وب).
2. **`cloudflared-wangp-web.service`**: تونل `Cloudflare Quick Tunnel` به پورت `7860` (لاگ: `/var/log/cloudflared-wangp-web.log`).
3. **`cloudflared-wangp-mcp.service`**: تونل `Cloudflare Quick Tunnel` به پورت `7866` با `--http-host-header 127.0.0.1:7866` (لاگ: `/var/log/cloudflared-wangp-mcp.log`).
4. **`freevideo-api.service`**: سرور سبک `FastAPI / Uvicorn` روی پورت `443` (`/root/rtx5090-api/api_server.py`) برای آپلود/دانلود یک‌تکه فایل‌ها (`/files/upload`, `/files/download`, `/files/fetch-url`).
5. **`cloudflared-tunnel.service`**: تونل `Cloudflare Quick Tunnel` به `https://127.0.0.1:443` با `--no-tls-verify` (لاگ: `/var/log/cloudflared-tunnel.log` و خروجی `journalctl -u cloudflared-tunnel`).

---

## ۳. محتوای دقیق فایل‌های پیکربندی و سرویس‌ها (`systemd` & Auth)

### الف) فایل رمز وب `WanGP`: `/root/WanGP/.wangp_auth_env`
```env
WANGP_AUTH_PASSWORD=Bazino-WO_SyxUeZLUnPI2r
```

### ب) `/etc/systemd/system/wangp.service`
```ini
[Unit]
Description=WanGP Unified Gradio Web/API + MCP Server (v2.1) with Web Auth
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/WanGP
EnvironmentFile=/root/WanGP/.wangp_auth_env
ExecStart=/root/WanGP/venv/bin/python /root/WanGP/wgp.py --profile 1 --server-port 7860 --auth --mcp-webui --mcp-host 127.0.0.1 --mcp-port 7866 --mcp-allow-read-file-system --output-dir /root/WanGP/outputs
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

### ج) `/etc/systemd/system/cloudflared-wangp-web.service`
```ini
[Unit]
Description=Cloudflare Quick Tunnel for WanGP Gradio Web/API (7860)
After=network.target wangp.service

[Service]
Type=simple
User=root
ExecStart=/usr/local/bin/cloudflared tunnel --url http://127.0.0.1:7860 --protocol http2 --logfile /var/log/cloudflared-wangp-web.log
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### د) `/etc/systemd/system/cloudflared-wangp-mcp.service`
```ini
[Unit]
Description=Cloudflare Quick Tunnel for WanGP MCP Server (7866)
After=network.target wangp.service

[Service]
Type=simple
User=root
ExecStart=/usr/local/bin/cloudflared tunnel --url http://127.0.0.1:7866 --http-host-header 127.0.0.1:7866 --protocol http2 --logfile /var/log/cloudflared-wangp-mcp.log
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### هـ) `/etc/systemd/system/freevideo-api.service`
```ini
[Unit]
Description=RTX 5090 WanGP HTTPS API
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/rtx5090-api
EnvironmentFile=/root/rtx5090-api/.api_env
Environment=PYTHONPATH=/root/rtx5090-api
ExecStart=/root/WanGP/venv/bin/uvicorn api_server:app --host 0.0.0.0 --port 443 --ssl-keyfile /root/rtx5090-api/ssl/freevideo.key --ssl-certfile /root/rtx5090-api/ssl/freevideo.crt --timeout-keep-alive 900
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

### و) `/etc/systemd/system/cloudflared-tunnel.service`
```ini
[Unit]
Description=Cloudflare Quick Tunnel for FreeVideo API
After=network.target freevideo-api.service

[Service]
Type=simple
User=root
ExecStart=/usr/local/bin/cloudflared tunnel --url https://127.0.0.1:443 --no-tls-verify --protocol http2 --logfile /var/log/cloudflared-tunnel.log
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

---

## ۴. موجودی مدل‌ها، چک‌پوینت‌ها و لوراها

### الف) `/root/WanGP/ckpts/` (مجموع حدود `67 GB` + پوشه‌های کمکی)
1. **مدل‌های `LTX 2.5 (22B Distilled)`:**
   - `ltx-2.5-22b-distilled_diffusion_model_int8_convrot.safetensors` (`19G`)
   - `ltx-2.5-22b_text_embedding_projection_bf16.safetensors` (`2.2G`)
   - `ltx-2.5-22b_video_embeddings_connector_int8_convrot.safetensors` (`1.6G`)
   - `ltx-2.5-22b_diffusion_video_vae_bf16.safetensors` (`1.4G`)
   - `ltx-2.5-22b_video_vae_bf16.safetensors` (`1.4G`)
   - `ltx-2.5-22b_audio_embeddings_connector_int8_convrot.safetensors` (`387M`)
   - `ltx-2.5-22b_vocoder_bf16.safetensors` (`247M`)
   - `ltx-2.5-22b_audio_vae_bf16.safetensors` (`102M`)
   - `ltx-2.5-22b-ic-lora-sdr-to-hdr-scene-emb.safetensors` (`13M`)
   - `ltx-2.5-spatial-upscaler-x2-1.0_bf16.safetensors` (`950M`)
   - `ltx-2.5-temporal-upscaler-x2-1.0_bf16.safetensors` (`250M`)
   - پوشه انکودر متن: `gemma4-12b-ltx-v1/`
2. **مدل‌های `MiniMax-H3 (20B)` (`Viggle Remake Swap` و `Ref2VA`):**
   - `MiniMax-H3-FL2VA-pruned_rank8_int8_convrot.safetensors` (`20G`) — برای `viggle_remake`
   - `MiniMax-H3-Ref2VA-pruned_rank8_int8_convrot.safetensors` (`20G`) — برای `minimax_h3_ref2va_pruned`
   - `MiniMax-H3-audio_vae_fp32.safetensors` (`578M`)
   - پوشه `minimax_h3/` (`minimax_h3_video_vae_int8_convrot.safetensors` + `minimax_h3_latent_upscaler_3d_bf16.safetensors`)
3. **پیش‌پردازش و VLM:**
   - `Qwen3-VL-32B-Instruct/`، `pose/` (`YOLOX` + `RTMPose`)، `rembg/` (`U2NET`).

### ب) `/root/WanGP/loras/`
- **`ltx2/` (`1.9G`):**
  - `ltx-2.3-22b-ic-lora-union-control-ref0.5.safetensors` (`625M`)
  - `ltx-2.5-22b-ic-lora-ingredients-0.9.safetensors` (`1.3G`)
- **`minimax_h3/` (`3.9G`):**
  - `viggle_remake_swap_bf16.safetensors` (`2.5G`)
  - `minimax_h3_lightx2v_ref2v_turbo_8step_alpha8_v1.1_768p_bf16.safetensors` (`1.3G`)
  - `minimax_h3_character_swap_v1.1_ref2va_fro.safetensors` (`77M`)

---

## ۵. فایل‌ها و پیکربندی سمت کلاینت ویندوز (`Publish-Studio`)

| مسیر روی ویندوز | نقش |
| :--- | :--- |
| `Publish-Studio\rtx5090-api\upload_to_server.py` | اسکریپت استاندارد آپلود فایل (ابتدا آدرس زنده `cloudflared-tunnel` را از سرور می‌گیرد و سپس فایل را آپلود می‌کند) |
| `Publish-Studio\rtx5090-api\rtx5090_api_client.py` | کلاینت یک‌تکه آپلود، دانلود و `fetch-url` روی پورت `443` (`--use-proxy` با `socks5h://127.0.0.1:10808`) |
| `Publish-Studio\rtx5090-api\wangp_mcp_connector.py` | پل محلی `stdio ↔ Streamable HTTP` برای اتصال Antigravity به `WanGP MCP` |
| `Publish-Studio\rtx5090-api\.wangp_mcp_config.json` | ذخیره آخرین آدرس‌های تونل MCP و Web |
| `C:\Users\payman\.gemini\config\mcp_config.json` | رجیستر سرور `wangp-rtx5090` در Antigravity |
| `Publish-Studio\RTX5090_API_GUIDE.md` | راهنمای عملیاتی استفاده روزانه از API/MCP |

---

## ۶. دستورالعمل گام‌به‌گام بازسازی کامل سرور از صفر (Disaster Recovery Playbook)

در صورت نابودی یا تغییر سرور (`Ubuntu 24.04` + درایور NVIDIA و CUDA نصب‌شده):

```bash
# ۱. نصب پیش‌نیازهای سیستم و ابزارها
apt-get update && apt-get install -y git python3-venv python3-pip ffmpeg curl
curl -L https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -o /usr/local/bin/cloudflared
chmod +x /usr/local/bin/cloudflared

# ۲. کلون و راه‌اندازی WanGP
cd /root
git clone https://github.com/deepbeepmeep/WanGP.git
cd /root/WanGP
python3 -m venv venv
/root/WanGP/venv/bin/pip install --upgrade pip
/root/WanGP/venv/bin/pip install -r requirements.txt
mkdir -p /root/WanGP/inputs /root/WanGP/outputs /root/WanGP/loras/minimax_h3 /root/WanGP/loras/ltx2

# ۳. تنظیم رمز احراز هویت وب WanGP
echo "WANGP_AUTH_PASSWORD=Bazino-WO_SyxUeZLUnPI2r" > /root/WanGP/.wangp_auth_env
chmod 600 /root/WanGP/.wangp_auth_env

# ۴. راه‌اندازی سرویس انتقال فایل پورت ۴۴۳ (/root/rtx5090-api)
mkdir -p /root/rtx5090-api/ssl
openssl req -x509 -newkey rsa:2048 -nodes -keyout /root/rtx5090-api/ssl/freevideo.key -out /root/rtx5090-api/ssl/freevideo.crt -days 3650 -subj "/CN=194.93.48.125"
# کپی api_server.py و .api_env در /root/rtx5090-api/

# ۵. دانلود لورای Viggle Remake Swap (بقیه چک‌پوینت‌ها در اولین اجرای هر مدل توسط WanGP خودکار دانلود می‌شوند)
curl -L -o /root/WanGP/loras/minimax_h3/viggle_remake_swap_bf16.safetensors \
  https://huggingface.co/DeepBeepMeep/MiniMax-H3/resolve/main/loras/viggle_remake_swap_bf16.safetensors

# ۶. ساخت فایل‌های ۵ سرویس بخش ۳ در /etc/systemd/system/ و فعال‌سازی آن‌ها
systemctl daemon-reload
systemctl enable --now wangp.service cloudflared-wangp-web.service cloudflared-wangp-mcp.service freevideo-api.service cloudflared-tunnel.service
```

### چک سلامت پس از بازسازی
```bash
systemctl is-active wangp cloudflared-wangp-web cloudflared-wangp-mcp freevideo-api cloudflared-tunnel
curl -s http://127.0.0.1:7866/mcp -I | head -n 1
```
پس از بالا آمدن سرویس‌ها، در ویندوز:
- برای آپلود فایل فقط از `python rtx5090-api\upload_to_server.py --file "<PATH>"` استفاده کنید.
- اگر IP سرور تغییر کرد، IP جدید را در `RTX5090_SSH_HOST` یا فایل‌های `upload_to_server.py` و `wangp_mcp_connector.py` جایگزین کنید.
