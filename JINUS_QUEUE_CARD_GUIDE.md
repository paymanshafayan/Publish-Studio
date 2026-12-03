# راهنمای رسمی ساخت و ثبت کارت در صف انتشار ژینوس ۱.۱.۰ (Jinus Queue Card Guide)

این سند مرجع قطعی ساخت کارت انتشار و قرار دادن آن در صف انتشار ژینوس ۱.۱.۰ بدون خطاهای متداول است.

## ۱. قوانین کلیدی کارت صف انتشار ژینوس ۱.۱.۰
1. **مسیر لوکال ژینوس ۱.۱.۰:** کارت‌ها باید در پوشهٔ `ready` قرار بگیرند، نه در ریشهٔ `publish-queue/`:
   - کارت: `C:\projects\jinus-v1.1.0\mailbox110\publish-queue\ready\<card_id>.json`
   - مدیا (ویدئو و کاور): `C:\projects\jinus-v1.1.0\mailbox110\publish-queue\media\`
2. **فیلدهای اجباری زمان‌بندی:** ژینوس و Zernio فیلدهای **`scheduledFor`** و **`publishAt`** را با افق زمانی قبرس شمالی (**`+03:00`**) می‌خوانند (مثال: `2026-12-03T17:00:00+03:00`).
3. **فرمت اجباری `platforms` برای Zernio:** باید آرایه‌ای از آبجکت‌ها باشد (نه رشتهٔ ساده)، شامل `platform` و `accountId`:
   ```json
   "platforms": [
     { "platform": "instagram", "accountId": "6b0e6f55293fb3cb1dea3852" }
   ]
   ```
4. **مدیا و کاور:**
   - کاور باید از خود ویدئوی نهایی (با زیرنویس/لوگوی نهایی) استخراج شود، نه از ویدئوی خام اولیه.
   - فایل ویدئو و کاور باید در `C:\projects\jinus-v1.1.0\mailbox110\publish-queue\media\` کپی شوند تا `/queue-media/<filename>` در رابط کاربری ژینوس لود شود.
5. **ممنوعیت پوش فایل ویدئو روی گیت‌هاب:** در صورت همگام‌سازی با ریپوی گیت‌هاب (`marketing-app-mailbox-110/publish-queue/ready/`), **فقط فایل JSON کارت** (حاوی مسیر لوکال `C:\Jinus-Media\...`) پوش می‌شود و هرگز فایل `.mp4` روی گیت‌هاب پوش نمی‌شود.

## ۲. دستور اجرای اسکریپت ساخت کارت
برای ساخت استاندارد کارت و کپی خودکار مدیا در ژینوس ۱.۱.۰ از اسکریپت `create_jinus_queue_card.py` استفاده کنید:

```powershell
python "C:\projects\Antigravity Bazino\Publish-Studio\create_jinus_queue_card.py" `
  --id "reel-example-tr" `
  --title "عنوان ریلز" `
  --video "C:\Jinus-Media\final_video.mp4" `
  --cover "C:\Jinus-Media\final_cover.jpg" `
  --scheduled-for "2026-12-03T17:00:00+03:00" `
  --caption "متن کپشن..." `
  --platform instagram `
  --account-id "6b0e6f55293fb3cb1dea3852"
```
