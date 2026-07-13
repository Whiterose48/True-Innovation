#!/usr/bin/env bash
# Self-healing demo server: cloudflare quick tunnel + uvicorn + a watchdog that
# AUTO RE-REGISTERS the LINE webhook when the tunnel URL changes or dies.
#
# The fix for "LINE keeps breaking": quick-tunnel URLs are ephemeral, so instead
# of re-registering by hand every time, the watchdog does it for you — WITHOUT
# needlessly churning the URL (it only rebuilds on a real process death).
#
# Start:  ./serve.sh
# Stop:   pkill -f serve.sh; pkill cloudflared; pkill -f 'uvicorn app.main'; pkill caffeinate
set -uo pipefail
cd "$(dirname "$0")"

PORT="${PORT:-8000}"
TUN_LOG="$(mktemp -t cf-tunnel)"
CF_PID=""; UV_PID=""; URL=""; REGISTERED=""

cleanup() { kill "$CF_PID" "$UV_PID" 2>/dev/null || true; }
trap cleanup EXIT

current_url() { grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$TUN_LOG" | tail -1; }

# sets globals URL + CF_PID IN THIS SHELL (must NOT be called via $(...), or the
# PID would be captured in a subshell and the watchdog could never track it).
start_tunnel() {
  pkill -f "cloudflared tunnel --url http://localhost:${PORT}" 2>/dev/null || true
  sleep 1; : > "$TUN_LOG"
  cloudflared tunnel --url "http://localhost:${PORT}" --no-autoupdate > "$TUN_LOG" 2>&1 &
  CF_PID=$!
  URL=""
  for _ in $(seq 1 30); do
    URL="$(current_url)"; [ -n "$URL" ] && break; sleep 1
  done
}

register() {   # $1 = base url
  local url="$1"
  if grep -q '^PUBLIC_BASE_URL=' .env 2>/dev/null; then
    sed -i '' "s|^PUBLIC_BASE_URL=.*|PUBLIC_BASE_URL=${url}|" .env
  else
    printf '\nPUBLIC_BASE_URL=%s\n' "$url" >> .env
  fi
  export PUBLIC_BASE_URL="$url"
  python3 register_webhook.py "$url"
  touch app/main.py            # nudge uvicorn --reload to refresh image URLs
  REGISTERED="$url"
}

# clean any stale processes from a previous run
pkill -f 'uvicorn app.main' 2>/dev/null || true
pkill -f 'cloudflared tunnel' 2>/dev/null || true
sleep 1

start_tunnel
if [ -z "$URL" ]; then echo "tunnel failed to start"; cat "$TUN_LOG"; exit 1; fi
register "$URL"

echo "=============================================================="
echo "  Webhook : ${URL}/webhook   (auto-registered with LINE)"
echo "  Self-healing ON — stable URL, re-registers only if it changes."
echo "  Mac kept awake so the tunnel doesn't die on sleep."
echo "=============================================================="

# app, kept awake so sleep can't kill the tunnel
caffeinate -dimsu uvicorn app.main:app --host 0.0.0.0 --port "${PORT}" --reload &
UV_PID=$!

# watchdog: only ACT on real problems (don't churn the URL on transient blips)
while true; do
  sleep 90
  # 1) tunnel process actually died -> rebuild + register
  if ! kill -0 "$CF_PID" 2>/dev/null; then
    echo "[watchdog] tunnel process down -> rebuilding"
    start_tunnel; [ -n "$URL" ] && register "$URL"; continue
  fi
  # 2) tunnel URL drifted (reconnect) -> just re-register (no rebuild)
  CUR="$(current_url)"
  if [ -n "$CUR" ] && [ "$CUR" != "$REGISTERED" ]; then
    echo "[watchdog] URL changed -> re-registering ${CUR}"; register "$CUR"
  fi
  # 3) app died -> restart
  if ! kill -0 "$UV_PID" 2>/dev/null; then
    echo "[watchdog] app down -> restarting"
    caffeinate -dimsu uvicorn app.main:app --host 0.0.0.0 --port "${PORT}" --reload &
    UV_PID=$!
  fi
done
