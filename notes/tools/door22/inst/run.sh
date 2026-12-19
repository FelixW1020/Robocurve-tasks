#!/bin/bash
# run.sh <out> <lot> <mode> [demo args]: run the door demo; a done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/door22/task
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/door22/$o; rm -f ~/door22/$o/done
DOOR_LOT=$lot python demo.py task.py ~/door22/$o --mode $mode "$@" > ~/door22/$o/log.txt 2>&1
echo $? > ~/door22/$o/done
