#!/bin/bash
# Antigravity's render loop: double-click once and leave this window open (Ctrl+C or close to stop).
# Antigravity writes a request into output/loop_go:  "refs [N ...]"  |  "season"  |  "episodes/<asmr_|lasttrain_>*.json [options]"
cd "$(dirname "$0")/.."
for f in ../.env .env; do
  if [ -f "$f" ]; then set -a; source "$f"; set +a; fi
done
: "${GOOGLE_CLOUD_PROJECT:?Set GOOGLE_CLOUD_PROJECT in your environment or .env (see .env.example)}"
export PYTHONUNBUFFERED=1 GOOGLE_CLOUD_PROJECT
PY=.venv/bin/python
mkdir -p output
echo "Waiting for requests from Antigravity… leave this window open."
while true; do
  if [ -f output/loop_go ]; then
    ARGS="$(cat output/loop_go)"; rm -f output/loop_go
    echo "LOOP_START $(date '+%F %T') args: $ARGS" > output/loop.log
    case "$ARGS" in
      refs|refs\ *) # shellcheck disable=SC2086
                    "$PY" make_refs.py ${ARGS#refs} 2>&1 | tee -a output/loop.log ;;
      season)       bash scripts/render_season.command 2>&1 | tee -a output/loop.log ;;
      episodes/asmr_*.json*|episodes/lasttrain_*.json*) # shellcheck disable=SC2086
                    bash run.sh $ARGS 2>&1 | tee -a output/loop.log ;;
      *)            echo "Ignored unexpected request: $ARGS" | tee -a output/loop.log ;;
    esac
    echo "LOOP_DONE $(date '+%F %T')" >> output/loop.log
    echo; echo "Done. Waiting for the next request…"
  fi
  sleep 5
done
