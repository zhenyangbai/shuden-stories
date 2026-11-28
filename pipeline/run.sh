#!/bin/bash
# Episode runner (drama.py for lasttrain_*). Uses ./.venv; creates it from requirements.txt if missing.
# Usage: bash run.sh episodes/asmr_*.json [--only N | --from N | --until N | --res 1080p | --captions]
set -e
cd "$(dirname "$0")"
for f in ../.env .env; do
  if [ -f "$f" ]; then set -a; source "$f"; set +a; fi
done
: "${GOOGLE_CLOUD_PROJECT:?Set GOOGLE_CLOUD_PROJECT in your environment or .env (see .env.example)}"
export GOOGLE_CLOUD_PROJECT
export PYTHONUNBUFFERED=1
PY=.venv/bin/python
[ -x "$PY" ] || { python3.12 -m venv .venv && .venv/bin/pip install -q -r requirements.txt; }
EP="$1"; shift || true
[ -n "$EP" ] || { echo "Usage: bash run.sh episodes/<episode>.json [options]"; exit 1; }
case "$(basename "$EP")" in lasttrain_*) SCRIPT=drama.py ;; *) SCRIPT=asmr.py ;; esac
"$PY" "$SCRIPT" "$EP" "$@"
