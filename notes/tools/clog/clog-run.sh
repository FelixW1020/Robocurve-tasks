#!/bin/bash
# clog-run.sh <out> <lot> <mode> [demo args]: run the clog demo; done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/put-a-clog-on-a-toddler-manikin
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/clog/$o; rm -f ~/clog/$o/done
CLOG_LOT=$lot python demo.py task.py ~/clog/$o --mode $mode "$@" > ~/clog/$o/log.txt 2>&1
echo $? > ~/clog/$o/done
