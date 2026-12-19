#!/bin/bash
# wait.sh <out> [every]: wait for ~/vein2/<out>/done on the instance (15 minutes at most), then print the summary
R=~/benchmark-tasks/notes/tools/remote.sh
for i in $(seq 1 90); do
  if $R run "test -f ~/vein2/$1/done" 2>/dev/null; then break; fi
  sleep 10
done
$R run "cat ~/vein2/$1/done; source /data/IsaacLab-Arena/yam.env >/dev/null 2>&1; python ~/vein2/sum.py $1 ${2:-20} ${3:-0} ${4:-9999} 2>&1 | tail -${5:-60}; grep -n -i 'error\|traceback\|veinkit\]' ~/vein2/$1/log.txt | head -8; tail -2 ~/vein2/$1/log.txt | cut -c1-300"
