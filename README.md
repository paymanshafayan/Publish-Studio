# استودیو انتشار بازینو (Bazino Publish Studio)

> ریپازیتوری مرکزی اسناد، ابزارهای تولید، خط لوله رندر پرسرعت RTX 5090 و اتوماسیون انتشار چندکاناله بازینو

---

## 📁 ساختار دسته‌بندی‌شده ریپازیتوری (Repository Architecture)

کلیه فایل‌ها و اسکریپت‌ها بر اساس وظیفه و ماژول در پوشه‌های مجزا سازمان‌دهی شده‌اند:

```text
Publish-Studio/
├── skills/                   # اسکیل‌های تخصصی نصب‌شده در ریپازیتوری
│   └── video-prompting/      # اسکیل مهندسی و تدوین پرامپت ویدیو و کاراکتر شیت (الزامی قبل از ساخت هر ویدیو)
├── .agents/skills/           # شناسایی خودکار اسکیل توسط ایجنت‌های محلی آنتی‌گراویتی
├── docs/                     # کلیه مستندات فنی، راهنماها و استانداردهای تولید محتوا
├── rtx5090-api/              # موتور رندر ابری RTX 5090 و مدیریت صف نامتقارن (FIFO + SSE)
├── video-production/         # ابزارهای تولید، مونتاژ، استخراج فریم و خط لوله Flow
├── browser-automation/       # اسکریپت‌های CDP، کنترل کروم، مانیتورینگ شبکه و نقشه DOM
├── collections/              # اسکرپ، تحلیل و رتبه‌بندی کالکشن‌ها و اکانت‌های برتر
├── ig-plan/                  # استراتژی، تقویم و برنامه‌ریزی هفتگی محتوای اینستاگرام
├── ig-viral/                 # هوش رقابتی، تحلیل ویدیوهای ترند و بانک الگوهای وایرال
├── ig-reel/                  # پکیج‌ها، زیرنویس‌ها، مانیفست‌ها و قالب‌های ریلز
├── ig-carousel/              # موتور تولید اسلایدهای کروسل و بسته‌های تصویری
├── carousel-template-v2/     # تمپلیت‌ها و فایل‌های گرافیکی لایه‌باز کروسل بازینو
├── github-tools/             # ابزارهای دریافت دارایی‌ها و همگام‌سازی با گیت‌هاب
├── inbox/                    # ورودی دستورات ایجنت آرنا برای سرور ۵۰۹۰ (<job_id>.json)
├── outbox/                   # خروجی و پاسخ‌های سرور ۵۰۹۰ به ایجنت آرنا (<job_id>.json)
├── PROJECT_GUIDE.md          # سند راهنمای جامع و یکپارچه عملیات پروژه
├── README.md                 # معرفی ریپازیتوری و نقشه راهنما
└── Publish-Studio.zip        # آرشیو کامل و یکپارچه کل استودیو
```

---

## 🗂 راهنمای پوشه‌ها و ماژول‌ها

### ۱. مستندات (`docs/`)
- `JINUS-PLAYBOOK.md`: پلی‌بوک جامع اتصال به ژینوس 1.1.0 از محیط آرنا (برای استفاده از ژینوس این فایل خوانده شود).
- `AGENT_BRIDGE_GUIDE.md`: راهنمای ارتباط ایجنت آرنا با سرور ۵۰۹۰ از طریق گیت‌هاب (inbox/outbox).
- `PROJECT_GUIDE.md`: راهنمای جامع عملیاتی و مرجع کامل فرآیندهای تولید.
- `GUIDE_AND_RULES.md`: قوانین قطعی تولید محتوا، دکترین کاراکتر شیت و زبان ترکی پیش‌فرض.
- `RTX5090_API_GUIDE.md`: مشخصات فنی API رندرینگ بلادرنگ سرور RTX 5090.
- `RTX5090_SERVER_ARCHITECTURE.md`: ساختار سخت‌افزاری و سرویس‌های سیستم‌دی سرور.
- `RTX5090_SERVER_PRODUCTION_GUIDE.md`: راهنمای تولید و پایپ‌لاین رندر روی سرور.
- `daily-content-production-guide-fa.md`: دستورالعمل روزانه تولید ریلز و پست.
- `ZERNIO_REEL_PUBLISHING_GUIDE.md`: راهنمای انتشار چندکاناله از طریق Zernio API.
- `carousel-content-pattern-fa.md`: الگوها و ساختار متنی پست‌های ورقه‌ای.

### ۲. موتور رندر ابری RTX 5090 (`rtx5090-api/`)
- `fast_render.py`: کلاینت رندر فوق‌سریع I2V و V2V با اتصال زنده SSE و بدون پولینگ.
- `upload_to_server.py`: اسکریپت استاندارد انتقال فایل با مکانیزم Retry به سرور رندر.
- `wangp_queue.py`: موتور صف غیرمسدودکننده سرور با پشتیبانی از پروتکل `assets://` و دانلود خودکار با `yt-dlp`.

### ۳. موتور تولید و اسمبلی ویدیو (`video-production/`)
- `assemble_final_reel.py`: ترکیب نهایی ویدیو، زیرنویس کارائوکه Whisper و صدا.
- `extract_ref_frames.py`: استخراج کی‌فریم‌های کلیدی از ویدیوی رفرنس.
- `setup_prompt.py` & `rename_and_add_to_prompt.py`: تنظیم و بهینه‌سازی خودکار پرامپت‌ها بدون توصیف ظاهری کاراکتر.
- `flow_engine.py` & `flow_work.py`: موتور پردازش خودکار مراحل ساخت ویدیو.
- `publish_zernio_reel.mjs`: اسکریپت انتشار خودکار ریلز آماده در شبکه‌های اجتماعی با Zernio.

### ۴. اتوماسیون مرورگر و CDP (`browser-automation/`)
- `open-chrome-cdp.ps1`: راه‌اندازی مرورگر گوگل کروم در پورت مستقل دیباگ (`9335`).
- `DOM_MATRIX_MAP.md` & `DOM_MATRIX_MAP.json`: نقشه کامل المان‌های DOM و سلکتورها.
- اسکریپت‌های بازرسی و تعامل (`inspect_*.py`, `click_*.py`, `check_*.py`, `test_*.py`).
- ابزارهای شبکه و دانلود مستقیم مدیا (`get_mp4_direct.py`, `download_via_browser_fetch.py`, `fetch_video_via_cdp.py`).

### ۵. تحلیل و استخراج کالکشن‌ها (`collections/`)
- اسکریپت‌های رتبه‌بندی سازندگان برتر (`rank_collections_creators.py`, `build_all_rankings_reports.py`).
- گزارش‌های جامع تحلیلی (`all_collections_creators_ranked.md/json`, `top10_collections_ranked.md/json`).
- استخراج‌کننده‌های عمیق پست‌ها (`deep_scroll_collections.py`, `fetch_all_collection_posts.py`, `scrape_all_saved_profiles.py`).

### ۶. برنامه‌ریزی، هوش وایرال و پکیج‌ها (`ig-plan/`, `ig-viral/`, `ig-reel/`, `ig-carousel/`)
- `ig-plan/`: جدول زمان‌بندی هفتگی و استراتژی انتشار محتوا.
- `ig-viral/`: ثبت و تحلیل ساختار ویدیوهای میلیونی جهت الهام‌گیری از فرمول‌های قلاب (Hook).
- `ig-reel/`: پکیج‌های بسته‌بندی‌شده ریلزها شامل کپشن، ویدیو و مانیفست.
- `ig-carousel/` & `carousel-template-v2/`: ابزارهای تولید اسلایدهای ۷ گانه کروسل با فونت‌ها و رنگ‌های سازمانی بازینو.

---

## ⚡ نحوه رندر سریع با سرور RTX 5090

```powershell
# رندر تصویر به ویدیو (I2V) با استفاده از دارایی‌های موجود روی سرور:
python rtx5090-api/fast_render.py `
  --mode i2v `
  --model minimax-h3 `
  --image "assets://farid/farid-character-sheet.jpg" `
  --prompt "Farid talking enthusiastically, cinematic lighting, realistic fluid motion" `
  --out "C:\Jinus-Sandbox\output.mp4"

# رندر ویدیو به ویدیو (V2V) مستقیم از لینک اینستاگرام:
python rtx5090-api/fast_render.py `
  --mode v2v `
  --model minimax-h3 `
  --video-url "https://www.instagram.com/reel/EXAMPLE_LINK/" `
  --prompt "Farid dynamic motion, cinematic lighting" `
  --out "C:\Jinus-Sandbox\recreated_reel.mp4"
```

---

## 📜 قوانین کلیدی پروژه بازینو
1. **قانون کاراکتر شیت:** هیچ توصیف ظاهری از کاراکتر در پرامپت نوشته نمی‌شود؛ هویت بصری منحصراً از تصویر رفرنس دریافت می‌گردد.
2. **ابعاد و خروجی:** منحصراً عمودی **9:16 (1080x1920)** با کیفیت بالا.
3. **زیرنویس:** کارائوکه با فونت **Anton (76-80px)** هماهنگ با Whisper.
4. **انتشار:** چندکاناله از طریق Zernio API به ۶ پلتفرم فعال با افق زمانی فاماگوستا (`+03:00`).

---

## 🔌 پل ریپو ← سرور ۵۰۹۰ برای ایجنت‌های فقط-گیت‌هاب (Repo Bridge)

ایجنتی که فقط به گیت‌هاب دسترسی دارد (مثل Arena.ai) با کامیت یک فایل JSON در `inbox/` به سرور کار می‌دهد و نتیجه را از `outbox/` می‌خواند. وب‌هوک گیت‌هاب سرور را در حدود ۱ ثانیه بیدار می‌کند؛ ویدیوها به‌صورت Release Asset (تگ `job-<id>`) برمی‌گردند.

- انواع کار: `render` (I2V/V2V، مدل `ltx-2.5` یا `minimax-h3`، `assets://` و `video_url`)، `status`، `assets_list`.
- راهنمای کامل فرمت‌ها و زمان‌های اندازه‌گیری‌شده: [`docs/AGENT_BRIDGE_GUIDE.md`](docs/AGENT_BRIDGE_GUIDE.md)
- پیاده‌سازی: `rtx5090-api/server/repo_bridge.py` و `repo-bridge.service`
