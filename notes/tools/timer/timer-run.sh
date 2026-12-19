#!/bin/bash
# timer-run.sh <out> <lot> <mode> [demo args]: run the timer demo; done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/set-a-wind-up-kitchen-timer
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/timer/$o; rm -f ~/timer/$o/done
TIMER_LOT=$lot python demo.py task.py ~/timer/$o --mode $mode "$@" > ~/timer/$o/log.txt 2>&1
echo $? > ~/timer/$o/done
