#!/bin/bash
# run.sh <out> <lot> <mode> [demo args]: run the footplates demo; a done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/foot/task
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/foot/$o; rm -f ~/foot/$o/done
FOOT_LOT=$lot python demo.py task.py ~/foot/$o --mode $mode "$@" > ~/foot/$o/log.txt 2>&1
echo $? > ~/foot/$o/done
