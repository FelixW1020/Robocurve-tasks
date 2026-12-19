#!/bin/bash
# cleco-wait.sh <out> [seconds]: block until that run is done, or for that many seconds (default 170); then its last lines
R=/private/tmp/claude-501/-Users-felixwang1020/60228438-ada4-4858-abdf-a8c59bb2f796/scratchpad/remote.sh
end=$(( $(date +%s) + ${2:-170} ))
while [ $(date +%s) -lt $end ]; do
  $R run "test -f ~/cleco/$1/done" 2>/dev/null && { echo "done: exit $($R run "cat ~/cleco/$1/done")"; break; }
  sleep 10
done
$R run "grep -E 'Traceback|Error|clecokit\]' ~/cleco/$1/log.txt | head -8; grep -oE '^step [0-9]+ [a-z0-9]+' ~/cleco/$1/log.txt | tail -1"
