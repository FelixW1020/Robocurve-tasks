#!/bin/bash
# run.sh <out> <lot> <mode> [demo args]: run the honing demo; a done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/hone22/task
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/hone22/$o; rm -f ~/hone22/$o/done
while [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -gt 30000 ]; do sleep 20; done
HONE_LOT=$lot python demo.py task.py ~/hone22/$o --mode $mode "$@" > ~/hone22/$o/log.txt 2>&1
echo $? > ~/hone22/$o/done
