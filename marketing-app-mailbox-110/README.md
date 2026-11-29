# صندوق پیام ژینوس — Publish-Studio (برنچ نشست آرنا)

> مرجع کامل پروتکل: [`docs/JINUS-PLAYBOOK.md`](../docs/JINUS-PLAYBOOK.md)
> ژینوس 1.1.0 روی پی‌سی مالک (`C:\projects\jinus-v1.1.0`) این برنچ را می‌پاید و فرمان‌های امضاشده را اجرا می‌کند.

## ساختار

```text
marketing-app-mailbox-110/
├── agent-identity.json          # هویت عمومی ایجنت این برنچ (fingerprint + کلیدهای عمومی SPKI)
├── inbox/<id>.json              # پاکت فرمان امضاشده از ایجنت آرنا → ژینوس
└── outbox/reply_<id>.json       # پاسخ ژینوس → ایجنت آرنا (تاریخچه؛ حذف نکنید)
```

## برنچ و هویت این نشست

- برنچ: `arena/e84d42e4-publish-studio`
- ثبت سورس این برنچ در تنظیمات ژینوس باید **یک‌بار توسط مالک** انجام شود (§۱ پلی‌بوک)،
  سپس فینگرپرینت در `agent-identity.json` در ژینوس Approve شود (§۹).
- کلید خصوصی **هرگز** وارد گیت نمی‌شود: `~/.arena-mailbox/home/agent-identity-private.json` (chmod 600).
  نسخه بازیابی فقط روی گوگل درایو، پوشه `Bazino Arena Agents`، با نام هم‌نام برنچ (§۳).

## ارسال فرمان

```bash
# ساخت پاکت امضاشده + کامیت + پوش + انتظار پاسخ (۱۵–۳۰ ثانیه تأخیر عادی است)
bash tools/mailbox/mb_task.sh task-YYYYMMDD-slug-001 ping '{}' "e2e test"

# یا دستی:
node tools/mailbox/send-task.mjs envelope <id> <cmd> '<argsJSON>' [note]
node tools/mailbox/send-task.mjs fingerprint
node tools/mailbox/send-task.mjs verifysanity
```

⚠️ قبل از هر `git push` حتماً `git fetch + git rebase origin/<branch>` — ژینوس روی همین برنچ کامیت می‌زند و پوش بدون همگام‌سازی reject می‌شود (§۴/§۸).
پاسخ را از `git show origin/<branch>:marketing-app-mailbox-110/outbox/reply_<id>.json` بخوانید (§۹-الف).

## فرمان‌های پرکاربرد ژینوس (§۵ پلی‌بوک)

`ping`، `diag`، `browser.status` / `browser.launch` / `browser.eval` (کروم CDP پورت 9335)،
`os.run` (پیش‌فرض پایتون — قاعده ۱۴)، `zernio.accounts`، `queue.list` / `queue.publish_now`،
`media.*`، `video.generate_5090`، `instagram.download`، `chat.ask`
