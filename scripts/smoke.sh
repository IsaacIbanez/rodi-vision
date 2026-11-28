#!/usr/bin/env bash
# Demo-server smoke test (T-140) — twin of scripts/smoke.ps1. Zero cold LLM calls, ~1-2 min.
#   bash scripts/smoke.sh                                  # http://localhost:8000
#   bash scripts/smoke.sh https://xxxx.trycloudflare.com
#   NO_BROWSER=1 bash scripts/smoke.sh                     # API checks only
# Exit code 1 only on FAIL. Details: eval/smoke.py.
cd "$(dirname "$0")/.."
PY=python3
for c in .venv/bin/python venv/bin/python .venv/Scripts/python.exe; do [ -x "$c" ] && { PY="$c"; break; }; done
command -v "$PY" >/dev/null 2>&1 || PY=python
exec "$PY" -m eval.smoke --url "${1:-http://localhost:8000}" ${NO_BROWSER:+--no-browser}
