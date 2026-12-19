#!/bin/bash
# sash-run.sh <out> <mode> [demo args]: run the sash demo on the instance; ~/sash/<out>/done when finished
source /data/IsaacLab-Arena/yam.env
cd ~/sash-task
o=$1; mode=${2:-full}; shift 2
mkdir -p ~/sash/$o; rm -f ~/sash/$o/done
python demo.py task.py ~/sash/$o --mode $mode "$@" > ~/sash/$o/log.txt 2>&1
echo $? > ~/sash/$o/done
