#!/bin/bash
# run.sh <out> <lot> <mode> [demo args]: run the tube demo; a done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/tube/task
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/tube/$o; rm -f ~/tube/$o/done
TUBE_LOT=$lot python demo.py task.py ~/tube/$o --mode $mode "$@" > ~/tube/$o/log.txt 2>&1
echo $? > ~/tube/$o/done
