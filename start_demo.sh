#!/usr/bin/env bash
# One-command demo boot: cloudflare quick tunnel + uvicorn.
#
# Order matters: the tunnel starts FIRST so its fresh URL can be written into
# .env (PUBLIC_BASE_URL) before uvicorn imports config.py. Every quick-tunnel
# start mints a NEW url, so after this script prints the webhook URL you must
# paste it into LINE Developers Console > Messaging API > Webhook settings
# (Update + Verify) — that part cannot be automated from here.
set -euo pipefail
cd "$(dirname "$0")"

PORT="${PORT:-8000}"
LOG="$(mktemp -t cloudflared-demo)"

cloudflared tunnel --url "http://localhost:${PORT}" --no-autoupdate > "$LOG" 2>&1 &
CF_PID=$!
trap 'kill "$CF_PID" 2>/dev/null || true' EXIT

echo "waiting for tunnel URL..."
URL=""
for _ in $(seq 1 30); do
  URL="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOG" | head -1 || true)"
  [ -n "$URL" ] && break
  sleep 1
done
if [ -z "$URL" ]; then
  echo "tunnel failed to start — log follows:" >&2
  cat "$LOG" >&2
  exit 1
fi

# persist for config.py so Flex image links point at the live tunnel
if grep -q '^PUBLIC_BASE_URL=' .env 2>/dev/null; then
  sed -i '' "s|^PUBLIC_BASE_URL=.*|PUBLIC_BASE_URL=${URL}|" .env
else
  printf '\nPUBLIC_BASE_URL=%s\n' "$URL" >> .env
fi

# also export into uvicorn's own env, so it wins even if dotenv isn't loaded
export PUBLIC_BASE_URL="$URL"

echo "=============================================================="
echo "  Tunnel : ${URL}"
echo "  Webhook: ${URL}/webhook"
echo "           paste into LINE Developers Console > Messaging API"
echo "           > Webhook settings > Update, then press Verify"
echo "           (Use webhook = ON; disable auto-reply in OA Manager)"
echo "=============================================================="

# --reload: code edits hot-apply on the SAME tunnel (no new URL per change).
# caffeinate: keep the Mac awake so it doesn't sleep and kill the quick tunnel
#   (the recurring "LINE stopped responding" cause). Drop it once you move to a
#   stable ngrok static domain. Stop anytime with: pkill caffeinate
caffeinate -dimsu uvicorn app.main:app --host 0.0.0.0 --port "${PORT}" --reload
