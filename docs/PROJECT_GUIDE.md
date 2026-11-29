> *آیا تو دارای قابلیت ویژن هستی و آیا این قابلیت در این جلسه فعال است ؟ ابتدا با یک تصویر داخل این ریپو این قابلیت را تست کن و جواب صادقانه بده. اگر جواب منفی است و در این جلسه قابلیت ویژن برایت فعال نیست ، خواندن فایل را ادامه نده . کار را متوقف کن و نتیجه تست قابلیت ویژن را به کارفرما اعلام کن.

# راهنمای جامع و یکپارچه پروژه استودیو انتشار بازینو (BAZINO PUBLISH STUDIO MASTER GUIDE)

> **وضعیت سند:** معتبر و مرجع عملیاتی یکپارچه ریپازیتوری `Publish-Studio`  
> **محیط کاری:** `https://github.com/paymanshafayan/Publish-Studio`  
> **سازمان‌دهی:** ساختار دسته‌بندی‌شده و ماژولار کامل ابزارها، اسکریپت‌ها و مستندات  
> ⚠️ **مرجع ژینوس:** برای استفاده از ژینوس، این فایل خوانده شود: [`docs/JINUS-PLAYBOOK.md`](docs/JINUS-PLAYBOOK.md)  
> ⚠️ **مرجع دستورالعمل‌ها و قوانین تولید:** [`docs/GUIDE_AND_RULES.md`](docs/GUIDE_AND_RULES.md)  

---

## ۱. چشم‌انداز، اصول بنیادین و مأموریت بازینو

پروژه **بازینو (Bazino)** یک پلتفرم جامع انتشار چندرسانه‌ای محتوای ویدیویی و تبلیغاتی در حوزه‌های سرگرمی، بازی و آموزش است. تمامی فرآیندهای تولید، تدوین، رندر و انتشار بر اساس خط‌مشی‌های استاندارد، اتوماسیون بدون وقفه و کیفیت بصری سینمایی طراحی شده‌اند.

### ۱.۱. کانال‌های انتشار ۶ گانه (Omnichannel)
انتشار محتوا به صورت یکپارچه و چندپلتفرمه صرفاً از طریق **Zernio API** انجام می‌پذیرد:
1. **اینستاگرام:** `@bazinopro`
2. **یوتیوب شورتس (YouTube Shorts)**
3. **تیک‌تاک (TikTok)**
4. **فیس‌بوک (Facebook)**
5. **کانال رسمی تلگرام (Telegram Channel)**
6. **واتس‌اپ بیزنس (WhatsApp Business)**

### ۱.۲. افق زمانی و زبان رسمی محتوا
- **افق زمانی انتشار:** فاماگوستا (`+03:00` UTC).
- **زبان پیش‌فرض تولید محتوا:** **ترکی استانبولی (Turkish)** به دلیل تمرکز مارکتینگ منطقه‌ای و الگوریتم‌های تعامل بالا (به استناد قانون ۱ در `docs/GUIDE_AND_RULES.md`).
- **زبان‌های دوم و سوم:** فارسی و انگلیسی (در سناریوها، زیرنویس‌ها یا متادیتای اختصاصی).

---

## ۲. ساختار ماژولار و دسته‌بندی‌شده ریپازیتوری (Repository Layout)

کلیه فایل‌های این مخزن بر اساس دسته‌بندی‌های عملیاتی زیر تفکیک شده‌اند:

```text
Publish-Studio/
├── docs/                     # کلیه مستندات فنی، راهنماها و استانداردهای تولید محتوا
│   ├── JINUS-PLAYBOOK.md     # پلی‌بوک اتصال به ژینوس 1.1.0 از آرنا (برای استفاده از ژینوس این فایل خوانده شود)
│   ├── AGENT_BRIDGE_GUIDE.md # راهنمای ارتباط ایجنت آرنا با سرور ۵۰۹۰ از طریق گیت‌هاب (inbox/outbox)
│   ├── PROJECT_GUIDE.md      # راهنمای جامع و یکپارچه عملیات پروژه
│   ├── GUIDE_AND_RULES.md    # دستورالعمل دائمی تولید محتوا و قوانین گوگل فلو و ویدز
│   ├── DOM_MATRIX_MAP.md     # ماتریکس تحلیلی المان‌های DOM گوگل فلو
│   ├── VIDS_DOM_MATRIX_MAP.md# ماتریکس تحلیلی المان‌های DOM گوگل ویدز
│   ├── GOOGLE_VIDS_PRODUCTION_GUIDE.md # راهنمای تخصصی تولید ویدیو با گوگل ویدز
│   └── ...                   # سایر راهنماهای تخصصی
├── browser-automation/       # اسکریپت‌های اتوماسیون مرورگر، CDP، ماتریکس DOM و ابزارهای تعاملی
│   ├── open-chrome-cdp.ps1   # راه‌اندازی کروم با پورت اشکال‌زدایی 9335 و پروفایل اختصاصی
│   ├── DOM_MATRIX_MAP.json   # ساختار دقیق کئوردینیت‌ها و سلکتورهای رابط کاربری گوگل فلو
│   ├── DOM_MATRIX_MAP.md     # مستند تشریحی عناصر DOM گوگل فلو
│   ├── VIDS_DOM_MATRIX_MAP.json # ساختار دقیق سلکتورهای رابط کاربری گوگل ویدز
│   ├── inspect_flow_live.py  # پایش وضعیت زنده تایل جنریت و کادر فلو
│   ├── inspect_char_studio.py# بازرسی و تعامل با استودیو کاراکتر در فلو
│   ├── click_nav_chars.py    # کلیک و ناوبری بین تب‌های کاراکترها
│   ├── test_click_generate.py# اسکریپت کلیک دکمه جنریت ویدیو
│   ├── trigger_and_monitor.py# ارسال فرمان جنریت و پایش پیوسته وضعیت تا اتمام
│   ├── download_via_browser_fetch.py # واکشی و دانلود مستقیم استریم ویدیو از مرورگر
│   ├── get_mp4_direct.py     # دریافت لینک مستقیم MP4 از شبکه مرورگر
│   └── ...                   # سایر ابزارهای بازرسی و تعامل DOM
├── video-production/         # ابزارهای تولید، مونتاژ، استخراج فریم و خط لوله Flow
│   ├── flow_engine.py        # موتور اصلی هدایت و اتوماسیون فلو
│   ├── flow_work.py          # جریان کاری و پایپ‌لاین تولید ویدیو در فلو
│   ├── setup_prompt.py       # پیکربندی و تزریق پرامپت استاندارد به کادر فلو
│   ├── rename_and_add_to_prompt.py # الصاق کاراکتر شیت بدون بازنویسی توصیف ظاهری
│   ├── download_video.py     # دانلود ویدیو جنریت‌شده با بالاترین کیفیت
│   ├── assemble_final_reel.py# مونتاژ نهایی ویدیو همراه با زیرنویس کارائوکه و صدا
│   ├── extract_ref_frames.py # استخراج فریم‌های رفرنس ویدیویی
│   └── publish_zernio_reel.mjs # انتشار چندکاناله خودکار از طریق Zernio API
├── rtx5090-api/              # موتور رندر ابری RTX 5090 و مدیریت صف نامتقارن (FIFO + SSE)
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

## ۳. قوانین طلایی تولید محتوای بازینو (Content Doctrine)

### ۳.۱. قانون اصالت کاراکتر و کاراکتر شیت (Character Sheet Doctrine)
- **ممنوعیت قطعی توصیف ظاهری در پرامپت (Visual Description Ban):**  
  هنگام تولید یا بازسازی ویدیو، به هیچ وجه رنگ مو، مدل لباس، رنگ چشم یا فرم صورت کاراکتر را در متن پرامپت توصیف **نکنید** (به استناد قانون ۳ در `docs/GUIDE_AND_RULES.md`). توصیف متنی منجر به تداخل (Bleeding) و نقض انسجام هویت بصری می‌شود.
- **هویت بصری ۱۰۰٪ از تصویر مرجع:**  
  تمام ویژگی‌های کاراکتر صرفاً از روی تصویر مرجع (Character Sheet) که بر روی سرور یا دیسک محلی قرار دارد خوانده می‌شود.
- **محتوای پرامپت:**  
  پرامپت فقط و فقط شامل: **حرکت کاراکتر، کنش داستانی (Action)، زاویه و حرکت دوربین (Camera Angle & Movement)، نورپردازی محیط، و دیالوگ/احساسات** است.

### ۳.۲. استانداردهای ویدیویی و زیرنویس کارائوکه
- **ابعاد و نرخ فریم:** فرمت عمودی نیتیو **9:16 (1080x1920)** بدون حاشیه مشکی یا کشیدگی تصویر.
- **تولید ویدیو با صدای همگام محلی (Native Lip-Sync):** تولید صدا و حرکت لب همگام مستقیماً از طریق مدل‌های ویدیویی گوگل فلو / ویدز یا سرور RTX 5090 انجام می‌گیرد.
- **زیرنویس داینامیک کارائوکه (Whisper Auto-Subtitle):**
  - استخراج کلمه به کلمه با تایم‌استمپ دقیق از طریق مدل Whisper بر اساس کلاسترهای ۲ تا ۳ کلمه‌ای.
  - فونت استاندارد: **Anton** با اندازه **76 تا 80 پیکسل**.
  - جعبه‌های متنی اختصاصی (Pill-box) کادر مستطیلی با گوشه‌های گرد و رنگ زغالی نیمه‌شفاف با حاشیه امن (`bottom-center` بالای دکمه‌های اینستاگرام).
  - هایلایت کلمه‌به‌کلمه زنده: کلمه جاری با رنگ فیروزه‌ای نئونی (`#22D3EE`) و سایر کلمات به رنگ سفید خالص (`#FFFFFF`).

### ۳.۳. بسته‌بندی نهایی محتوا (Ready-Media Package)
هر محتوای تاییدشده نهایی پیش از ورود به صف انتشار در ساختار زیر آرشیو و ذخیره می‌شود:
```
Ready-Media/<post-slug>/
├── video.mp4          (ویدیو نهایی 9:16 همراه با لب‌سینک و زیرنویس کارائوکه)
├── cover.jpg          (کاور رسمی و جذاب 9:16)
├── metadata.json      (عنوان، کپشن ۳ زبانه، هشتگ‌ها، زمان‌بندی انتشار)
└── assets/            (فایل‌های صوتی، کی‌فریم‌ها و ترنسکریپت خام)
```

---

## ۴. روش استفاده از گوگل فلو (Google Flow) برای ساخت ویدیو با اسکریپت‌ها و ماتریکس‌های DOM ریپو

برای ساخت ویدیو در محیط **Google Flow** و **Google Vids**، ایجنت یا کاربر **باید منحصراً از ماتریکس‌های استخراج‌شده و اسکریپت‌های اتوماسیون موجود در این مخزن** استفاده نماید تا از کلیک‌های کورکورانه، تغییر کئوردینیت‌ها و بروز خطاهای رابط کاربری جلوگیری شود.

### ۴.۱. ماتریکس‌های نقشه عناصر صفحات (DOM Matrix Maps)
پیش از اجرای هرگونه تعامل با صفحه مرورگر، ساختار المان‌ها باید از روی نقشه‌های ذخیره‌شده خوانده شود:
1. **ماتریکس رابط کاربری گوگل فلو (Google Flow DOM Matrix):**
   - **سند تشریحی و راهنمای ساختار:** [`docs/DOM_MATRIX_MAP.md`](docs/DOM_MATRIX_MAP.md) و [`browser-automation/DOM_MATRIX_MAP.md`](browser-automation/DOM_MATRIX_MAP.md)
   - **دیتابیس ساختاریافته سلکتورها و کئوردینیت‌ها:** [`browser-automation/DOM_MATRIX_MAP.json`](browser-automation/DOM_MATRIX_MAP.json)
   - *المان‌های کلیدی نگاشت‌شده:*
     - کادر ورود پرامپت (ProseMirror Rich Editor): سلکتورها و موقعیت‌های کلیک دقیق.
     - تایل‌های جنریت ویدیو (Video Tiles) و وضعیت پروگرس بار.
     - کلیدهای باز کردن کشوی تنظیمات (Settings Drawer) و انتخاب رزولوشن 1080p+.
     - پنل مدیریت استودیو کاراکترها (Character Studio) و دکمه‌های الصاق عکس مرجع.
     - دکمه‌های مستقیم دانلود فایل MP4 خروجی.
2. **ماتریکس رابط کاربری گوگل ویدز (Google Vids DOM Matrix):**
   - **سند تشریحی:** [`docs/VIDS_DOM_MATRIX_MAP.md`](docs/VIDS_DOM_MATRIX_MAP.md)
   - **فایل سلکتورهای JSON:** [`browser-automation/VIDS_DOM_MATRIX_MAP.json`](browser-automation/VIDS_DOM_MATRIX_MAP.json)
   - **راهنمای تخصصی تولید ویدیو با گوگل ویدز:** [`docs/GOOGLE_VIDS_PRODUCTION_GUIDE.md`](docs/GOOGLE_VIDS_PRODUCTION_GUIDE.md)

### ۴.۲. اسکریپت‌های اجرایی اتوماسیون گوگل فلو (Execution Automation Tools)
تمامی ابزارهای اجرایی در پوشه‌های `browser-automation/` و `video-production/` آماده استفاده هستند:

1. **راه‌اندازی مرورگر کروم تحت پروتکل اشکال‌زدایی (CDP):**
   - فایل: [`browser-automation/open-chrome-cdp.ps1`](browser-automation/open-chrome-cdp.ps1)
   - مرورگر را روی پورت مستقل `9335` با پروفایل اختصاصی `C:\Users\payman\.gemini\chrome-agent` باز می‌کند:
     ```powershell
     powershell -ExecutionPolicy Bypass -File "browser-automation/open-chrome-cdp.ps1"
     ```
2. **موتور اصلی پردازش و جریان کار فلو:**
   - موتور فلو: [`video-production/flow_engine.py`](video-production/flow_engine.py)
   - تسک‌های خط تولید: [`video-production/flow_work.py`](video-production/flow_work.py)
3. **آماده‌سازی پرامپت و الصاق کاراکتر شیت بدون تغییر چهره:**
   - تزریق پرامپت ساختاریافته به کادر فلو: [`video-production/setup_prompt.py`](video-production/setup_prompt.py)
   - الصاق تصویر مرجع بدون توصیف ظاهری: [`video-production/rename_and_add_to_prompt.py`](video-production/rename_and_add_to_prompt.py)
4. **کلیک و ارسال فرمان جنریت:**
   - ارسال کلیک شروع تولید: [`browser-automation/test_click_generate.py`](browser-automation/test_click_generate.py)
   - ارسال و مانیتورینگ خودکار: [`browser-automation/trigger_and_monitor.py`](browser-automation/trigger_and_monitor.py)
5. **پایش منظم ۱ دقیقه‌ای وضعیت جنریت (Active 1-Minute Polling):**
   - به استناد قانون ۷ در `docs/GUIDE_AND_RULES.md`، وضعیت کادر جنریت فلو باید دقیقاً هر ۱ دقیقه یک‌بار با اسکریپت زیر پایش شود:
   - فایل: [`browser-automation/inspect_flow_live.py`](browser-automation/inspect_flow_live.py)
6. **ناوبری استودیو کاراکترها و انتخاب کاراکتر شیت:**
   - بازرسی پنل کاراکترها: [`browser-automation/inspect_char_studio.py`](browser-automation/inspect_char_studio.py)
   - ناوبری و سوئیچ بین کاراکترها: [`browser-automation/click_nav_chars.py`](browser-automation/click_nav_chars.py)
7. **دانلود مستقیم ویدیو جنریت‌شده با بالاترین کیفیت (Native 1080p+):**
   - اسکریپت اصلی دریافت ویدیو: [`video-production/download_video.py`](video-production/download_video.py)
   - واکشی استریم خام مدیا از طریق مرورگر: [`browser-automation/download_via_browser_fetch.py`](browser-automation/download_via_browser_fetch.py)
   - اسنیف و دانلود لینک مستقیم MP4: [`browser-automation/get_mp4_direct.py`](browser-automation/get_mp4_direct.py)

### ۴.۳. گام‌های عملیاتی ساخت ویدیو در گوگل فلو (Step-by-Step Flow Workflow)
1. **راه‌اندازی نشست مرورگر:** اجرای `browser-automation/open-chrome-cdp.ps1` و هدایت تب به صفحه پروژه گوگل فلو.
2. **بررسی تطابق المان‌ها:** استعلام ساختار دکمه‌ها و کادر ورودی از طریق `browser-automation/DOM_MATRIX_MAP.json`.
3. **الصاق کاراکتر شیت مرجع:** الصاق تصویر چندزاویه‌ای کاراکتر (مانند کاراکتر شیت مونا در `Assets/mona/`) از طریق `video-production/rename_and_add_to_prompt.py`.
4. **تزریق پرامپت استاندارد ساختاریافته:** پرامپت استاندارد با استفاده از `video-production/setup_prompt.py` بدون هرگونه توصیف ظاهری در کادر ProseMirror درج می‌شود.
   - *نمونه ساختار پرامپت استاندارد فلو:*
     ```text
     Rely strictly on the provided character sheet for character identity, facial features, and styling. Maintain 100% character visual consistency throughout the shot. In [Location / Atmosphere with lighting]. [Action & Facial Expression], speaking in natural Istanbul Turkish with realistic lip-sync: "[Turkish Dialogue in Quotes]". Cinematic 9:16 vertical video, high resolution.
     ```
5. **ارسال فرمان ساخت و نظارت:** کلیک روی دکمه شروع ساخت با `browser-automation/test_click_generate.py` و آغاز حلقه پایش منظم ۱ دقیقه‌ای با `browser-automation/inspect_flow_live.py`.
6. **دریافت خروجی و انتقال به پردازش نهایی:** دانلود فایل با کیفیت 1080p+ از طریق `video-production/download_video.py` و ذخیره در `C:\Jinus-Media\` جهت اعمال زیرنویس کلمه‌به‌کلمه Anton با Whisper و قرارگیری در پکیج `Ready-Media/`.

---

## ۵. موتور رندر پرسرعت سرور ابری RTX 5090 (`rtx5090-api/`)

برای مواقعی که رندر فوق‌سریع بدون مرورگر یا بر پایه مدل‌های ابری مدنظر است، سرور اختصاصی ابری مجهز به پردازنده گرافیکی **NVIDIA RTX 5090 (32GB VRAM)** آماده بهره‌برداری است.

### ۵.۱. مشخصات فنی سرور و سرویس‌ها
- **آدرس مستقیم سرور:** `http://194.93.48.125:8000`
- **سرویس اصلی صف و رندر:** `wangp.service` (مستقر در `/root/rtx5090-api/`)
- **پوشه مرکزی دارایی‌های سرور:** `/root/Assets/`

### ۵.۲. معماری رخدادمحور و بدون پولینگ (Event-Driven / Zero-Polling Architecture)
سیستم مبتنی بر صف غیرمسدودکننده (FIFO Non-blocking Queue) و رویدادهای زنده بر بستر Server-Sent Events (SSE) است:
1. **ثبت تسک:** کلاینت تسک را به `/wangp/render` ارسال کرده و بلافاصله شناسه `job_id` دریافت می‌کند.
2. **اتصال بلادرنگ استریم (SSE Stream):** اسکریپت کلاینت از طریق `GET /wangp/events/{job_id}` منتظر رویداد لحظه‌ای اتمام رندر می‌ماند.
3. **دانلود و اعتبارسنجی خودکار:** به محض اتمام، فایل با چک‌سام امنیتی `sha256` دانلود می‌شود.

### ۵.۳. مدل‌ها و حالت‌های رندر پشتیبانی‌شده
- **مدل‌های هوش مصنوعی:**
  - `MiniMax-H3` (کیفیت سینمایی و فیزیک واقع‌گرایانه حرکت)
  - `LTX-Video 2.5` (رندر پرسرعت با وضوح بالا)
- **حالت‌های عملیاتی:**
  - **I2V (Image-to-Video):** تبدیل تصویر به ویدیو با حفظ ساختار کاراکتر شیت.
  - **V2V (Video-to-Video):** بازسازی ویدیوی رفرنس، انتقال سبک و تغییر کاراکتر بر روی ویدیوی اصلی.

---

## ۶. پروتکل‌های اختصاصی رندرینگ ابری

### ۶.۱. پروتکل ارجاع مستقیم دارایی‌های سرور (`assets://`)
برای جلوگیری از اتلاف حجم و پهنای باند جهت آپلود مداوم تصاویر تکراری کاراکترها، کلیه فایل‌های مرجع در `/root/Assets/` سرور مستقر هستند و با پیشوند `assets://` فراخوانی می‌شوند:
```bash
# نمونه ارجاع به کاراکتر فرید بدون نیاز به آپلود:
--image "assets://farid/farid-character-sheet.jpg"

# نمونه ارجاع به خانواده کارتونی:
--image "assets://animated-family/characters/armin/armin-front.png"
```

### ۶.۲. دانلود خودکار ویدیو از اینستاگرام و وب (`--video-url`)
در تسک‌های V2V و بازسازی ویدیو، با ارسال پارامتر `--video-url`، سرور بازینو از طریق `yt-dlp` بهینه‌شده، ویدیو را مستقیماً از اینستاگرام، تیک‌تاک یا یوتیوب دانلود و نرمال‌سازی می‌کند:
```bash
python rtx5090-api/fast_render.py `
  --mode v2v `
  --video-url "https://www.instagram.com/reel/DCXYZ123456/" `
  --prompt "Farid talking dynamically in modern room, cinematic lighting, realistic motion" `
  --out "C:\Jinus-Sandbox\farid_recreated.mp4"
```

---

## ۷. نگهداری سیستم، دیباگ و رفع بحران (Disaster Recovery)

در صورت بروز هرگونه اختلال، اقدامات زیر روی سرور اجرا می‌شود:
```bash
# بررسی سلامت سرویس صف رندر:
systemctl status wangp.service

# ری‌استارت سرویس صف:
systemctl restart wangp.service

# پایش کارت گرافیک RTX 5090:
nvidia-smi

# مشاهده لاگ‌های زنده رندر:
journalctl -u wangp.service -f -n 50
```

---

## ۸. قوانین غیرقابل‌نقض پروژه در محیط کاری
- **قانون عدم کامیت و پوش بدون اجازه صریح مالک:** تمام تغییرات فقط با دستور مستقیم مالک اعمال و ارسال می‌شوند.
- **دکترین انحصاری ۳ پوشه برای ذخیره فایل‌ها:**
  1. `C:\Jinus-Media` (رسانه‌ها و ویدیوهای نهایی)
  2. `C:\projects\Antigravity Bazino` (سورس‌کدها، اسناد و ابزارها)
  3. `C:\Jinus-Sandbox` (تست‌ها، اسکرچ‌ها و دانلودهای موقت)
- **ممنوعیت داده‌های ساختگی و ماک:** تمام تست‌ها و رندرها باید ۱۰۰٪ عملیاتی و روی سرور واقعی انجام شوند.

---

## ۹. 🔌 پل ریپو ← سرور ۵۰۹۰ برای ایجنت‌های فقط-گیت‌هاب (Repo Bridge)

ایجنتی که فقط به گیت‌هاب دسترسی دارد (مثل Arena.ai) با کامیت یک فایل JSON در `inbox/` به سرور کار می‌دهد و نتیجه را از `outbox/` می‌خواند. وب‌هوک گیت‌هاب سرور را در حدود ۱ ثانیه بیدار می‌کند؛ ویدیوها به‌صورت Release Asset (تگ `job-<id>`) برمی‌گردند.

- **انواع کار:** `render` (I2V/V2V، مدل `ltx-2.5` یا `minimax-h3`، `assets://` و `video_url`)، `status`، `assets_list`.
- **راهنمای کامل فرمت‌ها و زمان‌های اندازه‌گیری‌شده:** [`docs/AGENT_BRIDGE_GUIDE.md`](docs/AGENT_BRIDGE_GUIDE.md)
- **راهنمای استفاده از ژینوس:** برای استفاده از ژینوس این فایل خوانده شود: [`docs/JINUS-PLAYBOOK.md`](docs/JINUS-PLAYBOOK.md)
- **پیاده‌سازی:** `rtx5090-api/server/repo_bridge.py` و `repo-bridge.service`
