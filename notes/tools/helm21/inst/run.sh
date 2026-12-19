#!/bin/bash
# run.sh <out> <lot> <mode> [demo args]: run the helmet demo; a done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/helm21/task
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/helm21/$o; rm -f ~/helm21/$o/done
while [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -gt 38000 ]; do sleep 30; done
HELM_LOT=$lot python demo.py task.py ~/helm21/$o --mode $mode "$@" > ~/helm21/$o/log.txt 2>&1
echo $? > ~/helm21/$o/done
