#!/bin/bash
# wait.sh <out> [every]: wait for ~/vein/<out>/done on the instance (15 minutes at most), then print the summary
R=~/benchmark-tasks/notes/tools/remote.sh
for i in $(seq 1 90); do
  if $R run "test -f ~/vein/$1/done" 2>/dev/null; then break; fi
  sleep 10
done
$R run "cat ~/vein/$1/done; source /data/IsaacLab-Arena/yam.env >/dev/null 2>&1; python ~/vein/sum.py $1 ${2:-20} 2>&1 | tail -45; grep -n -i 'error\|traceback' ~/vein/$1/log.txt | head -5; tail -3 ~/vein/$1/log.txt | cut -c1-300"
