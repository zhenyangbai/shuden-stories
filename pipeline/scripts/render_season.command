#!/bin/bash
# Renders The Last Train season 1 (10 episodes, roughly an hour). Log: output/loop.log
cd "$(dirname "$0")/.."
mkdir -p output
echo "LOOP_START $(date '+%F %T') Last Train S1" > output/loop.log
for ep in episodes/lasttrain_s1e[0-9][0-9]_*.json; do
  echo; echo "===== $ep =====" | tee -a output/loop.log
  bash run.sh "$ep" 2>&1 | tee -a output/loop.log || echo "!! $ep failed — run again to resume (finished shots are kept)" | tee -a output/loop.log
done
echo "LOOP_DONE $(date '+%F %T')" >> output/loop.log
