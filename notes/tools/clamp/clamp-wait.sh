#!/bin/bash
# clamp-wait.sh <queue's first out> <out> [<out> ...] [-- every]: wait for the queue, fetch each result.json, print its summary
R=/private/tmp/claude-501/-Users-felixwang1020/60228438-ada4-4858-abdf-a8c59bb2f796/scratchpad/remote.sh
L=/private/tmp/claude-501/-Users-felixwang1020/60228438-ada4-4858-abdf-a8c59bb2f796/scratchpad/clamp/runs
q=$1; shift
until $R run "test -f ~/clamp/q-$q.done" 2>/dev/null; do sleep 15; done
for o in "$@"; do
  mkdir -p $L/$o
  $R get "clamp/$o/result.json" $L/$o/result.json 2>/dev/null
  echo "=== $o: exit $($R run "cat ~/clamp/$o/done")"
  $R run "grep -E 'Traceback|Error:|\[clampkit\]|out of reach' ~/clamp/$o/log.txt | sort | uniq -c | head -8"
  [ -f $L/$o/result.json ] && python3 /Users/felixwang1020/benchmark-tasks/notes/tools/clamp/clampsum.py $L/$o/result.json ${EVERY:-60} || $R run "tail -c 1500 ~/clamp/$o/log.txt"
done
