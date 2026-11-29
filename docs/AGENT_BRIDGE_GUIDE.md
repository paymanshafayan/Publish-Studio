# راهنمای ایجنت مخزن (Arena.ai) برای دسترسی به سرور RTX 5090 از طریق گیت‌هاب

ایجنتی که فقط به گیت‌هاب دسترسی دارد، با **کامیت یک فایل JSON در پوشه `inbox/`** به سرور کار می‌دهد و نتیجه را از **`outbox/`** می‌خواند. سرویس `repo-bridge` روی سرور با وب‌هوک گیت‌هاب بلافاصله (حدود ۱ ثانیه) فایل را برمی‌دارد.

## ۱. پروتکل
1. فایل `inbox/<job_id>.json` بسازید و روی برنچ `main` کامیت/پوش کنید.
   - `job_id` فقط شامل حروف انگلیسی، عدد، `_` `-` `.` (حداکثر ۶۴ کاراکتر) و **یکتا** باشد.
2. چند ثانیه بعد `outbox/<job_id>.json` ظاهر می‌شود (اول `queued`، بعد `completed` یا `failed`).
3. ویدیوی رندرشده به‌صورت **Release Asset** در تگ `job-<job_id>` قرار می‌گیرد؛ آدرس مستقیم در فیلد `download_url` است.
4. هر `job_id` فقط یک‌بار اجرا می‌شود. برای تکرار، `job_id` جدید بسازید.

> فقط پوش‌های روی `main` پردازش می‌شوند. فایل‌های `inbox/*.json` که `outbox` ندارند اجرا می‌شوند.

## ۲. انواع کار (`type`)

### `render` — ساخت ویدیو
```json
{
  "type": "render",
  "mode": "i2v",
  "model": "ltx-2.5",
  "image": "assets://farid/farid-character-sheet.jpg",
  "prompt": "The character smiles and waves, slow push in, soft light",
  "resolution": "704x1280",
  "length": 49
}
```
| فیلد | مقدار | توضیح |
|---|---|---|
| `mode` | `i2v` یا `v2v` | الزامی |
| `model` | `ltx-2.5` (پیش‌فرض) یا `minimax-h3` | |
| `prompt` | متن | الزامی. طبق قانون کاراکتر شیت، ظاهر کاراکتر را توصیف نکنید. |
| `image` | `assets://<مسیر>` یا مسیر روی سرور | برای i2v |
| `video` | `assets://...` یا مسیر روی سرور | برای v2v |
| `video_url` | لینک اینستاگرام/وب | سرور خودش با `yt-dlp` دانلود می‌کند (v2v) |
| `v2v_type` | `swap` (پیش‌فرض) / `continue` / `control` | |
| `resolution` | پیش‌فرض `704x1280` | |
| `length`, `steps`, `strength` | عدد | اختیاری |
| `audio` | `false` برای حذف صدا | پیش‌فرض `true` |

چند کار پشت‌سرهم فرستادن مجاز است؛ سرور آن‌ها را به‌ترتیب (FIFO) رندر می‌کند.

### `status` — وضعیت سرویس‌ها، GPU و آدرس تانل‌ها
```json
{ "type": "status" }
```

### `assets_list` — فهرست فایل‌های `Assets/` سرور
```json
{ "type": "assets_list", "path": "assets://farid" }
```

## ۳. فرمت نتیجه (`outbox/<job_id>.json`)
```json
{
  "job_id": "my-job-1",
  "status": "completed",
  "render_job_id": "wg_...",
  "render_seconds": 57.4,
  "size_bytes": 3706644,
  "sha256": "...",
  "total_seconds": 60.3,
  "release_url": "https://github.com/paymanshafayan/Publish-Studio/releases/tag/job-my-job-1",
  "download_url": "https://github.com/paymanshafayan/Publish-Studio/releases/download/job-my-job-1/my-job-1.mp4"
}
```
وضعیت‌ها: `queued` ← `completed` | `failed` (با فیلد `error`).

## ۴. زمان‌بندی‌های اندازه‌گیری‌شده (تست واقعی)
- کار `status`: حدود ۴ ثانیه پس از پوش، نتیجه در `outbox` بود.
- کار `render` (i2v، `ltx-2.5`، ۴۹ فریم): تأیید `queued` حدود ۴ ثانیه پس از پوش؛ رندر ۵۷٫۴ ثانیه (اولین رندر بعد از بوت سرور)؛ کل زمان تا `completed` حدود ۶۰ ثانیه.

## ۵. محدودیت‌ها و امنیت
- فقط سه نوع کار بالا مجازند؛ اجرای دستور دلخواه شل **وجود ندارد**.
- وب‌هوک با امضای HMAC تأیید می‌شود.
- در صورت قطع شدن وب‌هوک، سرویس هر ۲۰ ثانیه ریپو را هم بررسی می‌کند (پشتیبان).
- مقادیر `model`/`mode`/`v2v_type` خارج از فهرست رد می‌شوند.

## ۶. ساختار پیاده‌سازی
- [`rtx5090-api/server/repo_bridge.py`](../rtx5090-api/server/repo_bridge.py): سرویس پل (Python استاندارد، بدون وابستگی).
- [`rtx5090-api/server/repo-bridge.service`](../rtx5090-api/server/repo-bridge.service): یونیت systemd.
- روی سرور: `/root/repo-bridge/` (پورت `8788`، وب‌هوک `POST /hook`).
- پس از ری‌استارت سرور، سرویس خودکار بالا می‌آید؛ وب‌هوک به IP ثابت اشاره می‌کند و به آدرس تانل وابسته نیست. (آدرس تانل‌ها با `status` قابل استعلام است.)
