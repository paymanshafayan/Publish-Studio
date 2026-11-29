#!/usr/bin/env bash
# mb_task.sh — send a signed Jinus mailbox command and wait for the reply.
# Usage: mb_task.sh <id> <cmd> <argsJSON> [note]
# Implements docs/JINUS-PLAYBOOK.md §4/§8 (fetch+rebase before push, read reply via git show).
set -u
cd "$(git rev-parse --show-toplevel)" || exit 1

ID="${1:-}"
CMD="${2:-}"
if [ $# -ge 3 ]; then ARGS="$3"; else ARGS='{}'; fi
NOTE=""
if [ $# -ge 4 ]; then NOTE="$4"; fi

if [ -z "$ID" ] || [ -z "$CMD" ]; then
  echo "Usage: mb_task.sh <id> <cmd> <argsJSON> [note]" >&2
  exit 1
fi

BRANCH="$(git rev-parse --abbrev-ref HEAD)"
echo "== mb_task: id=$ID cmd=$CMD branch=$BRANCH"

# 1. Build signed envelope into marketing-app-mailbox-110/inbox/<id>.json
node tools/mailbox/send-task.mjs envelope "$ID" "$CMD" "$ARGS" "$NOTE" || exit 1

# 2. Sync with remote first (Jinus commits state/reply on the same branch)
git fetch origin || exit 1
if git rev-parse --verify "origin/$BRANCH" >/dev/null 2>&1; then
  git rebase "origin/$BRANCH" || exit 1
fi

# 3. Commit + push the envelope
git add "marketing-app-mailbox-110/inbox/$ID.json" || exit 1
if git diff --cached --quiet; then
  echo "== nothing to commit (envelope unchanged)"
else
  git commit -m "mailbox: $CMD $ID" || exit 1
fi
git push origin "HEAD:$BRANCH" || exit 1
echo "== pushed. waiting for reply (up to ~180s, Jinus delay is 15-30s)..."

# 4. Poll for reply via git show on the remote branch (robust vs working-tree races, §9-الف)
for i in $(seq 1 18); do
  sleep 10
  git fetch origin >/dev/null 2>&1 || true
  REPLY="$(git show "origin/$BRANCH:marketing-app-mailbox-110/outbox/reply_$ID.json" 2>/dev/null || true)"
  if [ -n "$REPLY" ]; then
    echo "== reply received:"
    echo "$REPLY"
    exit 0
  fi
  echo "  ... waiting ($((i*10))s)"
done

echo "== TIMEOUT: no reply yet. Jinus may not be watching this branch yet (owner must register the source), or Jinus is offline." >&2
echo "   Envelope is in marketing-app-mailbox-110/inbox/$ID.json on origin/$BRANCH — check outbox later." >&2
exit 2
