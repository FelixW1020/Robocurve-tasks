#!/bin/bash
# case23-run2.sh <taskdir> <out> <mode> [demo args]: as case23-run.sh, from ~/case23/<taskdir>
source /data/IsaacLab-Arena/yam.env
d=$1; o=$2; mode=${3:-full}; shift 3
cd ~/case23/$d
mkdir -p ~/case23/$o; rm -f ~/case23/$o/done
python -u demo.py task.py ~/case23/$o --mode $mode "$@" > ~/case23/$o/log.txt 2>&1
echo $? > ~/case23/$o/done
