# چند تصویر مرجع و ویدیوی مرجع — راهنمای کامل (۲۰۲۶-۱۲-۰۴)

> **دامنه:** `/wangp/render` روی سرور RTX 5090، پل مخزن (`repo_bridge.py`) و کلاینت `fast_render.py`.
> **کد تصمیم‌گیرنده:** [`reference_support.py`](../rtx5090-api/server/reference_support.py) — تنها جایی که نگاشت مراجع به مدل انجام می‌شود.
> **تست‌های آفلاین:** `python rtx5090-api/server/test_reference_support.py`

---

## ۱. خلاصهٔ یک‌خطی

از این پس هر جاب می‌تواند **تا ۴ تصویر مرجع** و **تا ۳ ویدیوی مرجع** بگیرد — با این شرط که مدل انتخابی از عهدهٔ آن برآید. ترکیب‌های غیرممکن با **خطای صریح ۴۰۰ در لحظهٔ ارسال** رد می‌شوند، نه اینکه بی‌صدا به یک مرجع تقلیل پیدا کنند.

---

## ۲. ماتریس توانایی مدل‌ها

| مدل | چک‌پوینت | تصویر مرجع | ویدیوی مرجع | تصویر + ویدیو با هم |
|---|---|---|---|---|
| `ltx-2.5` (تک‌تصویر) | `ltx2_25_22B_distilled` | **۱** | ✗ | ✗ |
| `ltx-2.5` (چندتصویر، خودکار) | `ltx2_25_22B_msr` | **۴** | ✗ | ✗ |
| `minimax-h3` | `minimax_h3_ref2va_pruned` | **۴** (سقف خود مدل ۹) | **۳** | ✅ |

**نکتهٔ صادقانه:** «۴ تصویر **همراه با** ویدیو» فقط با `minimax-h3` ممکن است. LTX-2.5 از طریق چک‌پوینت MSR چهار تصویر می‌گیرد ولی هیچ ورودی ویدیوی مرجعی در این API ندارد. این محدودیت مدل است، نه محدودیت کد ما — و در `reference_support.py` به‌صراحت مستند شده.

---

## ۳. شکل‌های پذیرفته‌شدهٔ فیلدها

| کلید | نوع | توضیح |
|---|---|---|
| `image` | رشته | یک مرجع (سازگار با گذشته) |
| `images` | آرایه | تا ۴ مرجع، **ترتیب مهم است** |
| `image_refs` | آرایه | معادل WanGP، پذیرفته می‌شود |
| `video` | رشته | یک ویدیوی مرجع (سازگار با گذشته) |
| `videos` | آرایه | تا ۳ ویدیوی مرجع |
| `video_guides` | آرایه | معادل WanGP |
| `video_url` | رشته | لینک اینستاگرام/وب؛ سرور با yt-dlp دانلود می‌کند |

اگر هم `image` و هم `images` بدهید، `image` اول فهرست می‌نشیند و تکراری‌ها حذف می‌شوند.

---

## ۴. نمونه: جاب پل با چهار تصویر و یک ویدیو

```json
{
  "type": "render",
  "mode": "i2v",
  "model": "minimax-h3",
  "images": [
    "/root/repo-bridge/repo-<hash>/bridge-inputs/mona.png",
    "/root/repo-bridge/repo-<hash>/bridge-inputs/farid.png",
    "assets://animated-family/backgrounds/living-room.jpg",
    "assets://animated-family/props/gift-box.png"
  ],
  "videos": ["/root/repo-bridge/repo-<hash>/bridge-inputs/motion-ref.mp4"],
  "prompt": "The two subjects from <Picture 1> and <Picture 2> react to the wrapped gift; <Video 1> supplies the camera move and pacing. Steady handheld feel, natural room tone.",
  "resolution": "576x1024",
  "length": 121,
  "audio": true
}
```

**پرامپت:** پروژه توضیح ظاهری کاراکتر را ممنوع کرده است. کتابخانهٔ `references_prompt_block()` فقط شماره‌گذاری می‌کند (`<Picture 1>`، `<Video 1>`) و هیچ ویژگی ظاهری را بازگو نمی‌کند — عمداً. تست `test_reference_support.py` بخش ۵ همین را تضمین می‌کند.

---

## ۵. نمونه: چهار تصویر با LTX-2.5

```json
{
  "type": "render",
  "mode": "i2v",
  "model": "ltx-2.5",
  "images": ["ref1.png", "ref2.png", "ref3.png", "ref4.png"],
  "prompt": "...",
  "resolution": "576x1024",
  "length": 121
}
```

به‌طور خودکار روی چک‌پوینت `ltx2_25_22B_msr` می‌رود، `video_prompt_type = "KI"` و `remove_background_images_ref = 1` می‌گیرد. با MSR، مرجع اول **پس‌زمینه** و بقیه سوژه‌ها هستند (یا با حالت `I` تا ۴ سوژه/شیء). مدل MSR باید روی سرور موجود باشد؛ اولین اجرا آن را دانلود می‌کند (لورا + slot embeddings).

---

## ۶. خطاهای صریح (۴۰۰ در لحظهٔ ارسال)

| درخواست | پاسخ |
|---|---|
| ۵ تصویر | `At most 4 reference images are allowed (got 5).` |
| ۴ ویدیو | `At most 3 reference videos are allowed (got 4).` |
| `ltx-2.5` + ویدیوی مرجع | `ltx-2.5 takes no reference video through this API…` |
| `ltx-2.5` v2v با ۲ تصویر | `ltx-2.5 v2v accepts only one reference image…` |
| `minimax-h3` بدون هیچ مرجع | `minimax-h3 needs at least one image or reference video.` |

---

## ۷. اندپوینت جدید: `GET /wangp/capabilities`

پاسخ نمونه:

```json
{
  "max_image_refs": 4,
  "max_reference_videos": 3,
  "accepted_job_fields": { "...": "..." },
  "models": [
    {"model": "ltx-2.5", "checkpoint": "ltx2_25_22B_distilled",
     "max_images": 1, "multi_ref_checkpoint": "ltx2_25_22B_msr",
     "multi_ref_max_images": 4, "images_and_video_together": false}
  ]
}
```

قبل از هر جاب جدید، این را صدا بزنید تا مطمئن شوید سرور واقعاً نسخهٔ جدید را اجرا می‌کند.

---

## ۸. کلاینت ویندوز

```powershell
# چهار تصویر
python rtx5090-api\fast_render.py --mode i2v --model ltx-2.5 `
  --images C:\refs\a.png C:\refs\b.png C:\refs\c.png C:\refs\d.png `
  --length 121 --prompt "..."

# دو تصویر + یک ویدیوی مرجع
python rtx5090-api\fast_render.py --mode i2v --model minimax-h3 `
  --images C:\refs\mona.png C:\refs\farid.png `
  --videos C:\refs\motion.mp4 `
  --length 121 --prompt "..."
```

`--image` و `--video` تک‌مقداری سر جای خود می‌مانند؛ `--images`/`--videos` با هم قابل ترکیب‌اند.

---

## ۹. نکتهٔ عملیاتی: SCP

`fast_render.py` فایل‌های محلی را خودش با SHA-256 آپلود می‌کند. اگر SSH روی شبکه سقوط می‌کند، همان‌طور که قبلاً دیدیم، مسیر جایگزین این است که فایل‌ها را در برنچ بگذارید و مسیر `/root/repo-bridge/repo-<hash>/...` را بدهید — پل خودش آن‌ها را می‌بیند و آپلود لازم نیست.

---

## ۱۰. سابقهٔ استقرار روی سرور (۲۰۲۶-۱۲-۰۴)

| گام | نتیجه |
|---|---|
| ماژول‌ها | `wangp_queue.py` (md5 `b4ba00f2…`) و `reference_support.py` (md5 `5bbbfd3c…`) از کلون پل در `/root/repo-bridge/repo-1a8e2935…/rtx5090-api/server/` روی `/root/rtx5090-api/` نصب شدند. بکاپ‌ها: `wangp_queue.py.bak-20261204-1243` |
| اتصال روتر | فایل زندهٔ `/root/rtx5090-api/api_server.py` از قبل خط ۷۱۱–۷۱۲ را داشت: `from wangp_queue import router as wangp_router` + `app.include_router(wangp_router)` — نیازی به پچ نبود |
| ری‌استارت | `systemctl restart freevideo-api` → `active`؛ هیچ خطای بوت در journal |
| `GET /wangp/capabilities` | بدون کلید: `401`؛ با `X-API-Key`: `200` و ماتریس کامل (max_image_refs=4، max_reference_videos=3، دو مدل) |
| اعتبارسنجی سریع | `POST /wangp/render` با h3 + ۴ تصویر + ۱ ویدئو → `200` و job در صف؛ `reference_plan` = `{variant: ref2va, checkpoint: minimax_h3_ref2va_pruned, images: 4, videos: 1}` |

### درسی که باید بماند

* `shared/api.py` در WanGP خودش کمبود `I`/`KI` را وقتی `image_refs` هست استنتاج می‌کند:
  `apply_media_flag_defaults()` اولین مقدار مجازِ دارای حرف `I` را به `video_prompt_type` اضافه می‌کند.
  بنابراین برای h3 نوشتن `V-U` کافی است و لازم نیست دستی `I-V-U` بسازیم.
* LTX-2.5 MSR در `defaults/ltx2_25_22B_msr.json` این‌ها را لازم دارد: LoRA
  `LTX-2.5-Licon-MSR-V1_bf16.safetensors` (≈۱.۳ GB) و
  `LTX-2.5-Licon-MSR-V1_slot_embeddings_bf16.safetensors` (≈۸۴ KB). اگر روی سرور دانلود نشده
  باشند، اولین جاب MSR آن‌ها را از HuggingFace می‌گیرد — پس اولین اجرا کندتر است.

---

## ۱۱. نتیجهٔ تست‌های زنده روی سرور (۲۰۲۶-۱۲-۰۴)

هر دو مسیر روی سرور واقعی اجرا و تا تولید فایل MP4 تأیید شدند.

| # | درخواست | چک‌پوینت | نتیجه | زمان |
|---|---|---|---|---|
| ۱ | `minimax-h3` — ۴ تصویر + ۱ ویدئو (۵ث) | `minimax_h3_ref2va_pruned` | ✅ `wg_20261204_125934_70d243` — ۱۰.۲ MB | ۳۷۱ث |
| ۲ | `ltx-2.5` — ۴ تصویر (۱۲۱ فریم، ۷۰۴×۱۲۸۰) | `ltx2_25_22B_msr` | ✅ `wg_20261204_132525_cd9eeb` — ۹.۷ MB | ۳۹ث |

| ۳ | `minimax-h3` — **آپلود چندبخشی** ۲ تصویر + ۱ ویدئو (`images=`/`videos=`) | `minimax_h3_ref2va_pruned` | ✅ `wg_20261204_133152_fde335` — ۱۰.۷ MB | ۳۵۱ث |

`reference_plan` در هر سه جاب دقیق ثبت شد: `{variant: ref2va|msr-multi, images: 4, videos: 1|0, image_ref_mode: ...}`.

### دو اشکالی که فقط تست زنده لو داد (و اصلاح شد)

1. **`image_prompt_type = "TE"` باعث شکست MSR می‌شد.**
   WanGP حرف `E` را «فریم پایانی» می‌خواند و با پیام `You must provide an End Image` جاب را رد می‌کرد.
   MSR فریم پایانی ندارد؛ مقدار درست `T` است (فقط کلید متنی). اکنون `reference_support.apply()` مقدار `T` می‌گذارد.

2. **`video_prompt_type = "KI"` برای ردیف شیت‌های کاراکتر غلط بود.**
   در MSR، `KI` یعنی «تصویر ۱ بک‌گراند است و تصاویر ۲..۵ سوژه‌اند» و `I` یعنی «همه سوژه‌اند».
   اکنون پیش‌فرض `I` است و تنها با `background_first=true` (فیلد جدید `/wangp/render`) به `KI` تبدیل می‌شود.

### نکتهٔ زمان‌بندی

جاب MSR در اولین اجرا ممکن است LoRA/slotهای MSR را از HuggingFace دانلود کند
(≈۱.۳ GB + ۸۴ KB). در تست ما وزن‌ها از قبل کش شده بودند و جاب در ۳۹ ثانیه تمام شد.

### دسترسی SSH

در جریان این کار، پورت ۲۲ سرور برای سندباکس آرنا بسته شد؛ همهٔ دستورها از مسیر ژینوس
(`os.run` → SSH از ویندوز مالک) اجرا شدند. کد روی `/root/rtx5090-api/` مستقر است و
کلون پل (`/root/repo-bridge/repo-1a8e2935…/`) خودش با هر `os.run` همگام می‌شود.
