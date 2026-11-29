#!/usr/bin/env bash
# Rodi Vision demo server, low-memory mode (T-105) — Linux/macOS/Git Bash twin of scripts/demo.ps1.
#
#   bash scripts/demo.sh             # backend (serves app/dist) + Cloudflare tunnel
#   NO_TUNNEL=1 bash scripts/demo.sh # local only
#   PORT=8000 (default)
#
# Builds app/dist only if stale, runs ONE uvicorn process (1 worker, no --reload, no Vite), starts the tunnel,
# prints the phone URL and restarts whatever dies (a restarted tunnel gets a NEW URL). Ctrl+C stops all.
# Logs: data/cache/demo/*.log
set -u
cd "$(dirname "$0")/.."
PORT="${PORT:-8000}"
LOG=data/cache/demo
mkdir -p "$LOG"
info() { echo "[demo $(date +%H:%M:%S)] $*"; }

# T-171: use the first Python that can import the backend's dependencies (a half-installed .venv used to make the
# backend die and restart every 5 s); if none can, stop with the command that fixes it.
PY=""
for c in .venv/bin/python venv/bin/python .venv/Scripts/python.exe python3 python; do
  { [ -x "$c" ] || command -v "$c" >/dev/null 2>&1; } || continue
  if "$c" -c "import uvicorn, fastapi, multipart" >/dev/null 2>&1; then PY="$c"; break; fi
  info "$c cannot import uvicorn/fastapi (dependencies not installed there)."
done
if [ -z "$PY" ]; then
  echo "  The backend dependencies are not installed. From the repo root run:  python -m pip install -r requirements.txt"
  exit 1
fi
info "Python: $PY"

# 1. build app/dist if missing or older than its sources
if [ -z "${NO_BUILD:-}" ]; then
  if [ ! -f app/dist/index.html ] || [ -n "$(find app/src app/public app/index.html app/package.json \
        -newer app/dist/index.html -type f 2>/dev/null | head -1)" ]; then
    info "app/dist missing or stale: building the web app..."
    (cd app && { [ -d node_modules ] || npm ci; } && npm run build) || { info "build failed"; exit 1; }
  else
    info "app/dist is up to date (no build)."
  fi
fi

BPID=""; TPID=""; URL=""
start_backend() {
  "$PY" -m uvicorn backend.main:app --host 0.0.0.0 --port "$PORT" --workers 1 >"$LOG/backend.log" 2>&1 &
  BPID=$!; info "backend started (pid $BPID) on http://localhost:$PORT"
}
start_tunnel() {
  : >"$LOG/tunnel.log"
  if command -v cloudflared >/dev/null 2>&1; then
    cloudflared tunnel --no-autoupdate --url "http://localhost:$PORT" >"$LOG/tunnel.log" 2>&1 &
  else
    npx -y cloudflared tunnel --no-autoupdate --url "http://localhost:$PORT" >"$LOG/tunnel.log" 2>&1 &
  fi
  TPID=$!; URL=""; info "tunnel starting (pid $TPID)..."
}
stop_all() {
  info "stopping backend and tunnel..."
  [ -n "$TPID" ] && { pkill -P "$TPID" 2>/dev/null; kill "$TPID" 2>/dev/null; }
  [ -n "$BPID" ] && { pkill -P "$BPID" 2>/dev/null; kill "$BPID" 2>/dev/null; }
  exit 0
}
trap stop_all INT TERM

start_backend
[ -z "${NO_TUNNEL:-}" ] && start_tunnel
tick=0
while true; do
  sleep 5; tick=$((tick + 1))
  if ! kill -0 "$BPID" 2>/dev/null; then info "backend DIED; see $LOG/backend.log. Restarting..."; start_backend; fi
  if [ -z "${NO_TUNNEL:-}" ]; then
    if ! kill -0 "$TPID" 2>/dev/null; then info "tunnel DIED. Restarting: the phone URL WILL CHANGE."; start_tunnel; fi
    if [ -z "$URL" ]; then
      URL=$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOG/tunnel.log" 2>/dev/null | head -1)
      [ -n "$URL" ] && printf '\n  PHONE URL: %s\n  check:     %s/api/salud\n\n' "$URL" "$URL"
    fi
  fi
  if [ $((tick % 12)) -eq 0 ]; then
    rss=$(ps -o rss= -p "$BPID" 2>/dev/null | awk '{print int($1/1024)}')
    info "alive · backend RAM ${rss:-?} MB · ${URL:-http://localhost:$PORT}"
  fi
done
