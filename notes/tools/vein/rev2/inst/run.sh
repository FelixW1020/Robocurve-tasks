#!/bin/bash
# run.sh <out> <lot> <mode> [demo args]: run the needle-stick demo; a done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/vein2/task
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/vein2/$o; rm -f ~/vein2/$o/done
VEIN_LOT=$lot python demo.py task.py ~/vein2/$o --mode $mode "$@" > ~/vein2/$o/log.txt 2>&1
echo $? > ~/vein2/$o/done
