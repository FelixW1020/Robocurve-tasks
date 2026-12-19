#!/bin/bash
# cann23-run.sh <out> <rig> <mode> [demo args]: run the cannula demo; a done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/cann23/task
o=$1; rig=${2:-probe}; mode=${3:-full}; shift 3
mkdir -p ~/cann23/$o; rm -f ~/cann23/$o/done
while [ "$(ps -eo args | grep -c -E '^python .*[d]emo.py|[i]nspect-robots run')" -gt 2 ]; do sleep 20; done
CANN_RIG=$rig python -u demo.py task.py ~/cann23/$o --mode $mode "$@" > ~/cann23/$o/log.txt 2>&1
echo $? > ~/cann23/$o/done
