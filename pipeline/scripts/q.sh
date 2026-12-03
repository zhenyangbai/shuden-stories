cd "$(dirname "$0")/.."   # works from the Mac or the Antigravity workspace
for i in $(seq 1 32); do
  if [ ! -f output/loop_go ] && tail -1 output/loop.log | grep -q LOOP_DONE; then
    echo "$1" > output/loop_go; sleep 7
    if head -1 output/loop.log | grep -qF "$1"; then echo QUEUED_OK; exit 0; fi
  fi; sleep 5; done; echo BUSY
