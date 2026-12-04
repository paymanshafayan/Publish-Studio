# راهنمای کامل سیستم جدید رندر سرور RTX 5090 (`I2V / V2V + صف انتظار + وب‌هوک`)

> **مسیر سند:** `C:\projects\Antigravity Bazino\Publish-Studio\RTX5090_API_GUIDE.md`
> **سند معماری و بازیابی سرور:** `C:\projects\Antigravity Bazino\Publish-Studio\RTX5090_SERVER_ARCHITECTURE.md`
> **موتور سرور:** `WanGP v20.21` (`/root/WanGP`) متصل به روتر صف و وب‌هوک (`/root/rtx5090-api/wangp_queue.py`)
> **پوشه ابزارها در ویندوز:** `C:\projects\Antigravity Bazino\Publish-Studio\rtx5090-api\`

---

## ۱. روش استاندارد و اصلی تولید ویدئو (`fast_render.py` + `/wangp/render`)

در سیستم جدید، دیگر نیازی به ساخت فایل JSON موقت، ارسال دستی به MCP یا تنظیم تایمر برای چک کردن پایان رندر نیست. **یک دستور واحد** تمام مراحل زیر را به‌صورت خودکار انجام می‌دهد:

1. دریافت آدرس زنده فعلی تونل `Cloudflare` از سرور و تشخیص خودکار پروکسی.
2. آپلود یک‌تکه فایل ورودی (تصویر یا ویدئو) با تایید `SHA-256` (در صورت محلی بودن مسیر).
3. ثبت کار در **صف انتظار ترتیبی FIFO سرور** (`POST /wangp/render`) با پشتیبانی از **`I2V`** و **`V2V`** و امکان انتخاب مدل **`ltx-2.5`** یا **`minimax-h3`**.
4. اتصال آنی به **استریم رویداد سرور (`SSE /wangp/events/{job_id}`)** و ارسال **وب‌هوک (`webhook_url`)** در صورت تنظیم؛ به محض اتمام رندر روی GPU، فایل `.mp4` همان لحظه به `C:\Jinus-Media\` دانلود می‌شود.

### دستورات آماده اجرا (`fast_render.py`)

```powershell
# ۱. تبدیل تصویر به ویدئو (I2V) با مدل سریع LTX 2.5 (۸ استپ + صدا):
python rtx5090-api\fast_render.py --mode i2v --model ltx-2.5 --image "C:\path\to\image.jpg" --length 121 --prompt "Your prompt..."

# ۲. تبدیل تصویر به ویدئو (I2V) با مدل MiniMax-H3:
python rtx5090-api\fast_render.py --mode i2v --model minimax-h3 --image "C:\path\to\image.jpg" --length 121 --prompt "Your prompt..."

# ۳. تبدیل ویدئو به ویدئو / تعویض شخصیت (V2V) با MiniMax-H3 (Viggle Remake Swap):
python rtx5090-api\fast_render.py --mode v2v --model minimax-h3 --v2v-type swap --video "C:\path\to\src.mp4" --image "C:\path\to\keyframe.jpg" --length 243 --prompt "Your prompt..."

# ۴. تبدیل ویدئو به ویدئو با LTX 2.5 (ادامه ویدئو یا کنترل حرکت):
python rtx5090-api\fast_render.py --mode v2v --model ltx-2.5 --v2v-type continue --video "/tmp/src.mp4" --image "/tmp/keyframe.jpg" --length 81 --prompt "Your prompt..."
# یا برای کنترل حرکت (control):
python rtx5090-api\fast_render.py --mode v2v --model ltx-2.5 --v2v-type control --video "C:\path\to\src.mp4" --image "C:\path\to\ref.jpg" --strength 0.9 --length 121 --prompt "Your prompt..."

# ۵. ارسال چند کار پشت سر هم به صف انتظار بدون معطلی (--no-wait):
python rtx5090-api\fast_render.py --mode i2v --model ltx-2.5 --image "C:\img1.jpg" --prompt "..." --no-wait
python rtx5090-api\fast_render.py --mode i2v --model minimax-h3 --image "C:\img2.jpg" --prompt "..." --no-wait

# ۶. استفاده از کاراکتر شیت و مراجع داخل پوشه Assets سرور (بدون نیاز به آپلود مجدد!):
python rtx5090-api\fast_render.py --mode i2v --model ltx-2.5 --image "assets://farid/farid-character-sheet.jpg" --length 121 --prompt "..."

# ۷. استفاده مستقیم از لینک اینستاگرام / وب به‌عنوان ویدئوی مرجع V2V (دانلود خودکار روی سرور با yt-dlp):
python rtx5090-api\fast_render.py --mode v2v --model minimax-h3 --v2v-type swap --video-url "https://www.instagram.com/reel/..." --image "assets://animated-family/mother_bazino/mother-character-sheet.jpg" --length 243 --prompt "..."
# (اگر --video را هم با http/https بدهید خودکار به شکل لینک دانلود می‌شود)

# ۸. استفاده از وب‌هوک برای دریافت نتیجه در سرویس بیرونی (اختیاری):
python rtx5090-api\fast_render.py --mode i2v --model ltx-2.5 --image "C:\img.jpg" --webhook-url "https://example.com/hook" --prompt "..."
```

### پارامترهای کلیدی `fast_render.py`
| پارامتر | مقادیر مجاز / توضیح |
| :--- | :--- |
| `--mode` | `i2v` (تصویر به ویدئو) یا `v2v` (ویدئو به ویدئو) — اجباری |
| `--model` | `ltx-2.5` (پیش‌فرض، سریع ۸ استپ با صدا) یا `minimax-h3` |
| `--v2v-type` | `swap` (جایگزینی شخصیت)، `continue` (ادامه ویدئو)، `control` (کنترل حرکت) |
| `--image` / `--video` | مسیر فایل روی ویندوز (آپلود خودکار)، مسیر `assets://...` یا `Assets/...` روی سرور، یا مسیر `/tmp/...` |
| `--video-url` | لینک ریلز/پست اینستاگرام یا وب (سرور خودش با `yt-dlp` دانلود و به‌عنوان مرجع استفاده می‌کند) |
| `--resolution` | ابعاد خروجی (پیش‌فرض: `704x1280`) |
| `--length` | تعداد فریم (`49` ≈ `2s`، `81` ≈ `3.4s`، `121` ≈ `5s`، `243` ≈ `10.1s`) |
| `--steps` | تعداد مراحل رندر (پیش‌فرض `8` برای `LTX 2.5`) |
| `--no-audio` | غیرفعال کردن تولید صدا (به‌طور پیش‌فرض صدا فعال است) |
| `--webhook-url` | آدرس وب‌هوک برای ارسال `POST` خودکار پس از اتمام رندر |
| `--out` | مسیر خروجی لوکال (پیش‌فرض: `C:\Jinus-Media\<job_id>.mp4`) |
| `--no-wait` | فقط ثبت در صف سرور و خروج فوری با `job_id` |

---

## ۲. اندپوینت‌های API صف و وب‌هوک روی سرور (`freevideo-api` + `wangp_queue.py`)

تمامی درخواست‌ها با هدر `X-API-Key` از طریق تونل زنده `cloudflared-tunnel` قابل فراخوانی هستند:

| متد و مسیر | کاربرد |
| :--- | :--- |
| `POST /wangp/render` | ثبت درخواست `i2v` یا `v2v` (`ltx-2.5` یا `minimax-h3`) در صف FIFO با پشتیبانی از آپلود فایل، **تا ۴ تصویر مرجع**، **تا ۳ ویدیوی مرجع**، `webhook_url` و بازگرداندن فوری `job_id` |
| `GET /wangp/capabilities` | جدول توانایی مدل‌ها: چند تصویر، چند ویدیو، و اینکه آیا تصویر و ویدیو با هم ممکن است |
| `GET /wangp/queue` | مشاهده کار در حال اجرا (`current_job_id`)، تعداد کارهای منتظر (`pending_count`) و ۲۰ کار اخیر |
| `GET /wangp/jobs/{job_id}` | دریافت وضعیت لحظه‌ای و مسیر دانلود (`download_path`) یک جاب مشخص |
| `GET /wangp/events/{job_id}` | استریم لحظه‌ای `Server-Sent Events (SSE)` برای بیدار شدن آنی به محض پایان رندر (`event: done`) |

برای چند مرجع و ویدیوی مرجع به [`RTX5090_MULTI_REFERENCE_GUIDE.md`](RTX5090_MULTI_REFERENCE_GUIDE.md) رجوع کنید.

---

## ۳. آپلود و دانلود مستقیم فایل (`upload_to_server.py` و `rtx5090_api_client.py`)

- **برای آپلود فایل به سرور حتماً باید از `upload_to_server.py` استفاده شود** (این اسکریپت ابتدا آدرس زنده تونل را از سرور چک می‌کند و سپس فایل را با کنترل `SHA-256` به `/tmp/` می‌فرستد):
  ```powershell
  python rtx5090-api\upload_to_server.py --file "C:\Jinus-Sandbox\input.mp4"
  # یا با مسیر دلخواه مقصد:
  python rtx5090-api\upload_to_server.py --file "C:\Jinus-Sandbox\input.mp4" --remote-path "/tmp/input.mp4"
  ```
- **برای دانلود مستقیم فایل از `/tmp/` سرور یا دریافت لینک وب/اینستاگرام:**
  ```powershell
  # دریافت آدرس زنده تونل فایل:
  ssh root@194.93.48.125 "journalctl -u cloudflared-tunnel --no-pager | grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' | tail -n 1"

  # دانلود از /tmp/ سرور:
  python rtx5090-api\rtx5090_api_client.py --base-url "https://<FILE_TUNNEL>.trycloudflare.com" --download-file "/tmp/output.mp4" --out "C:\Jinus-Media\output.mp4" --use-proxy
  ```

---

## ۴. رابط وب Gradio و MCP (`WanGP v20.21`)

- **رابط وب (با لاگین رمزدار):** برای مشاهده آدرس زنده وب و گالری سرور:
  ```bash
  ssh root@194.93.48.125 "grep -oE 'https://[a-zA-Z0-9-]+\.trycloudflare\.com' /var/log/cloudflared-wangp-web.log | head -n 1"
  ```
- **کانکتور MCP (`wangp-rtx5090`):** از طریق `rtx5090-api\wangp_mcp_connector.py` به `127.0.0.1:7866/mcp` متصل است و در صف مشترک با Gradio و `fast_render.py` کار می‌کند.

---

## ۵. قانون `FFmpeg` و مدیریت سرویس‌ها

- **پردازش نهایی فقط روی ویندوز:** روی سرور RTX 5090 فقط رندر مدل‌های هوش مصنوعی انجام می‌شود؛ هرگونه مونتاژ، برش، زیرنویس یا تغییر ابعاد ریلز (`1080x1920`) منحصراً روی ویندوز با `FFmpeg` انجام شود.
- **بررسی سریع سرویس‌های سرور:**
  ```bash
  systemctl status wangp.service freevideo-api.service cloudflared-tunnel.service cloudflared-wangp-web.service cloudflared-wangp-mcp.service
  ```
