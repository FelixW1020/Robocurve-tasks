#!/bin/bash
# clamp-run.sh <out> <lot> <mode> [demo args]: run the clamp demo; done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/reassemble-a-sanitary-tri-clamp-joint
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/clamp/$o; rm -f ~/clamp/$o/done
CLAMP_LOT=$lot python demo.py task.py ~/clamp/$o --mode $mode "$@" > ~/clamp/$o/log.txt 2>&1
echo $? > ~/clamp/$o/done
