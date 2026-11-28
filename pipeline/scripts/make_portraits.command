#!/bin/bash
# Double-click to make Saki and Ren reference photos with Nano Banana 2.1 (~1 minute). Log: output/portraits.log
cd "$(dirname "$0")/.."
for f in ../.env .env; do
  if [ -f "$f" ]; then set -a; source "$f"; set +a; fi
done
: "${GOOGLE_CLOUD_PROJECT:?Set GOOGLE_CLOUD_PROJECT in your environment or .env (see .env.example)}"
export GOOGLE_CLOUD_PROJECT PYTHONUNBUFFERED=1
PY=.venv/bin/python
"$PY" portraits.py 2>&1 | tee output/portraits.log
echo "PORTRAITS_DONE $(date '+%F %T')" >> output/portraits.log
open portraits
echo; echo "Done — this window can be closed."
