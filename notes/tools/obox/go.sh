#!/bin/bash
# go.sh <out> <mode> [demo args]: sync the task to the instance, run one demo mode there, wait, copy the results back
# and print a summary. Results land in notes/submission/old-work-box-swing-clamps/rev1/<out>/.
H=yam-eval-launchable-5a3064
SSH="ssh -o ConnectTimeout=15 -o ServerAliveInterval=5 -o ServerAliveCountMax=4"
T=~/wt-obox/tasks/old-work-box-swing-clamps
N=~/benchmark-tasks/notes/submission/old-work-box-swing-clamps/rev1
o=$1; mode=$2; shift 2
rsync -a -e "$SSH" --exclude __pycache__ --exclude .pytest_cache $T/ $H:~/obox/task/ || exit 1
rsync -a -e "$SSH" ~/benchmark-tasks/notes/tools/obox/inst/ $H:~/obox/inst/
$SSH $H "cd ~/obox && rm -rf $o && mkdir -p $o && (nohup setsid bash inst/run.sh $o $mode $* > /dev/null 2>&1 < /dev/null &) ; sleep 1"
for i in $(seq 1 400); do
  sleep 12
  if $SSH $H "test -f ~/obox/$o/done" 2>/dev/null; then break; fi
done
mkdir -p $N/$o
rsync -a -e "$SSH" $H:~/obox/$o/ $N/$o/
grep -E "Traceback|Error" $N/$o/log.txt | tail -3
python3 ~/benchmark-tasks/notes/tools/obox/summ.py $N/$o
