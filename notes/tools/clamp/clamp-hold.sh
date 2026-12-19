#!/bin/bash
# clamp-hold.sh <queue's first out> [seconds]: block until that queue is done, or for that many seconds (default 170)
R=/private/tmp/claude-501/-Users-felixwang1020/60228438-ada4-4858-abdf-a8c59bb2f796/scratchpad/remote.sh
end=$(( $(date +%s) + ${2:-170} ))
while [ $(date +%s) -lt $end ]; do
  $R run "test -f ~/clamp/q-$1.done" 2>/dev/null && { echo done; exit 0; }
  sleep 12
done
$R run "date -u +%H:%M:%S; grep -oE '^step [0-9]+' ~/clamp/*/log.txt | tail -1"
