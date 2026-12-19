#!/bin/bash
# case23-run.sh <out> <mode> [demo args]: run the demo in ~/case23/task; TUCK_* and BOX_* in the environment pass through.
source /data/IsaacLab-Arena/yam.env
cd ~/case23/task
o=$1; mode=${2:-full}; shift 2
mkdir -p ~/case23/$o; rm -f ~/case23/$o/done
python -u demo.py task.py ~/case23/$o --mode $mode "$@" > ~/case23/$o/log.txt 2>&1
echo $? > ~/case23/$o/done
