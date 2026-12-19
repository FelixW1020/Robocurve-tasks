#!/bin/bash
# shade-run.sh <out> <lot> <mode> [demo args]: run the lampshade demo; done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/fit-a-lampshade-on-a-table-lamp
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/shade/$o; rm -f ~/shade/$o/done
SHADE_LOT=$lot python demo.py task.py ~/shade/$o --mode $mode "$@" > ~/shade/$o/log.txt 2>&1
echo $? > ~/shade/$o/done
