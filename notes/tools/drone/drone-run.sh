#!/bin/bash
# drone-run.sh <out> <lot> <mode> [demo args]: run the demo; done file when finished.
source /data/IsaacLab-Arena/yam.env
cd ~/calibrate-a-drones-compass-by-turning-it
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/drone/$o; rm -f ~/drone/$o/done
DRONE_LOT=$lot python demo.py task.py ~/drone/$o --mode $mode "$@" > ~/drone/$o/log.txt 2>&1
echo $? > ~/drone/$o/done
