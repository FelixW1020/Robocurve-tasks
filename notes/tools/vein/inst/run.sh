#!/bin/bash
# run.sh <out> <lot> <mode> [demo args]: run the needle-stick demo; a done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/vein/task
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/vein/$o; rm -f ~/vein/$o/done
VEIN_LOT=$lot python demo.py task.py ~/vein/$o --mode $mode "$@" > ~/vein/$o/log.txt 2>&1
echo $? > ~/vein/$o/done
