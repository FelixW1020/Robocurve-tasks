#!/bin/bash
# fan-run.sh <out> <lot> <mode> [demo args]: run the fan demo; done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/put-a-table-fan-back-together
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/fan/$o; rm -f ~/fan/$o/done
FAN_LOT=$lot python demo.py task.py ~/fan/$o --mode $mode "$@" > ~/fan/$o/log.txt 2>&1
echo $? > ~/fan/$o/done
