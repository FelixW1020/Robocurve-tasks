#!/bin/bash
# ball-run.sh <out> <lot> <mode> [demo args]: run the demo; done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/find-the-dead-tennis-balls-by-their-bounce
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/ball/$o; rm -f ~/ball/$o/done
BALL_LOT=$lot python demo.py task.py ~/ball/$o --mode $mode "$@" > ~/ball/$o/log.txt 2>&1
echo $? > ~/ball/$o/done
