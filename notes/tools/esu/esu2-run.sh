#!/bin/bash
# esu2-run.sh <out> <lot> <mode> [demo args]: run the revised pencil demo; done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/esu2-task
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/esu2/$o; rm -f ~/esu2/$o/done
ESU_LOT=$lot python demo.py task.py ~/esu2/$o --mode $mode "$@" > ~/esu2/$o/log.txt 2>&1
echo $? > ~/esu2/$o/done
