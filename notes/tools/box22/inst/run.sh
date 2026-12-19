#!/bin/bash
# run.sh <out> <lot> <mode> [demo args]: run the box demo; a done file when finished. Env BOX_START / BOX_SKIP pass through.
source /data/IsaacLab-Arena/yam.env
cd ~/box22/task
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/box22/$o; rm -f ~/box22/$o/done
BOX_LOT=$lot python demo.py task.py ~/box22/$o --mode $mode "$@" > ~/box22/$o/log.txt 2>&1
echo $? > ~/box22/$o/done
