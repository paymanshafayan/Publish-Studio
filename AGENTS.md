# AGENTS.md — قواعد اجباری ایجنت‌ها در این ریپو

> این فایل کوتاه و الزام‌آور است. قبل از هر کاری زیر را بخوانید.

## ۱) قبل از هر تماس با ژینوس: دفترچه را حتماً بخوان

قبل از استفادهٔ **هر** ابزار ژینوس/میل‌باکس — یعنی هر اجرای `tools/mailbox/mb_task.sh` یا هر دستوری که از طریق میل‌باکس به پی‌سی مالک یا سرور RTX 5090 می‌رود (`os.run`، `media.download_github`، کلون/چرخهٔ Release، رندر ویدیویی، دانلود فایل‌ها، چک دیسک/GPU) — **حتماً اول فایلِ زیر را باز کن و بخوان:**

```
docs/JINUS-PLAYBOOK.md
```
(نسخهٔ آنلاین/برنچ: https://github.com/paymanshafayan/Publish-Studio/blob/arena/e84d42e4-publish-studio/docs/JINUS-PLAYBOOK.md)

بخش‌های حداقلی که باید خوانده شوند: **§۲ هویت ایجنت همین برنچ** (اثرانگشت و وضعیت تأیید)، **§۳ بازیابی هویت پس از ریست سندباکس**، **§۴ پروتکل میل‌باکس**، **§۵ کاتالوگ دستورها**، **§۸ چک‌لیست شروع نشست**، **§۹ قواعد امنیت/صداقت ژینوس**. اگر این فایل خوانده نشده باشد، هیچ `mb_task.sh` اجرا نشود — حتی برای یک دستور ساده و حتی «قبلاً» هم خوانده شده باشد.

## ۲) وضعیت هویت همین برنچ (ثبت‌شده در گیت)

- اثرانگشت ثبت‌شده در `marketing-app-mailbox-110/agent-identity.json`: **`8b09:3f77:54b1:b844`** (برچسب: Arena portal agent e84d42e4 — branch arena/e84d42e4-publish-studio — 2026-11-29).
- ریست سندباکس **۲۰۲۶-۱۲-۰۵** کلید خصوصی محلی را پاک کرد. بازیابی از روی فایل درایو `Bazino Arena Agents/arena-agent-e84d42e4-fingerprint-8b09-3f77-54b1-b844.recovery.json` (id: `1CHJ6kmxZw26RfOqTp6A8KTys5WelmjBW`) انجام شد و `fingerprint`/`verifysanity` پاس دادند — **بدون نیاز به تأیید جدید مالک**. (کلید موقت `b429:…` که اشتباه ساخته شده بود، با بازیابی صحیح جایگزین شد.)
- کلید خصوصی **هرگز** وارد گیت نمی‌شود، حتی به‌صورت بسته‌بندی‌شده یا base64.

## ۳) احیای ریپو پس از ریست سندباکس

ریست سندباکس ممکن است `.git` را به کامیت پایه (مثلاً `d196acc…`) برگرداند در حالی که فایل‌های کاری دست‌نخورده می‌مانند. روش احیا (انجام‌شده در ۲۰۲۶-۱۲-۰۵):

```bash
git fetch origin
git checkout origin/<branch> -- .   # بازگرداندن همهٔ فایل‌های tracked به وضعیت origin
git reset --hard origin/<branch>    # هد را به origin منتقل می‌کند؛ فایل‌های untracked حذف نمی‌شوند
# سپس فایل‌های جدید untracked (مثل کارهای ناتمام این نشست) را با دقت بررسی و به‌صورت جداگانه commit کن
```

## ۴) روش استاندارد ارسال فرمان و گرفتن پاسخ

1. پاکت ساخت: `node tools/mailbox/send-task.mjs envelope <id> <cmd> '<argsJSON>' "<note>"`
2. `git fetch origin` + `git rebase origin/<branch>` **قبل از** push (در غیر این‌صورت push رد می‌خورد).
3. commit + push پاکت در `marketing-app-mailbox-110/inbox/<id>.json`.
4. پاسخ را با `git fetch origin` + `git show origin/<branch>:marketing-app-mailbox-110/outbox/reply_<id>.json` بخوان (یا منتظر بمان با `mb_task.sh`).
5. فایل‌های stale داخل `marketing-app-mailbox-110/inbox/` را هرگز push نکن؛ state روی origin معتبر است (`git restore --source=origin/<branch> -- marketing-app-mailbox-110`).
6. دانلود از GitHub Releases از **سندباکس بسته است** (`release-assets.githubusercontent.com` قطع)؛ از `media.download_github` (حالت `github_api_authenticated` بدون توکن در چت) استفاده کن و نتیجه را با `size_bytes` و سپس `certutil -hashfile … SHA256` در برابر `sha256` خودِ پل تطبیق بده.

## ۵) اشاره‌گرها

- دفترچهٔ ژینوس (منبع حقیقت): `docs/JINUS-PLAYBOOK.md`
- پل رندر از گیت‌هاب + آی‌پی سرور 5090 و مدارک RTX: `docs/RTX5090_API_GUIDE.md` و `docs/AGENT_BRIDGE_GUIDE.md`
- پلای‌بوک گذشته از رشته‌ها/بخش‌های قدیمی میل‌باکس (`marketing-app-mailbox/` بدون `-110`) استفاده نکن؛ نسخهٔ کانونی **`marketing-app-mailbox-110/`** است.
- این ریپو روی برنچ `arena/e84d42e4-publish-studio` کار می‌کند؛ همهٔ pushها به همان برنچ.
