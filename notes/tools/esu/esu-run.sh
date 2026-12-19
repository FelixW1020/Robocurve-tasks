#!/bin/bash
# esu-run.sh <out> <lot> <mode> [demo args]: run the pencil demo; done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/holster-an-electrosurgical-pencil
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/esu/$o; rm -f ~/esu/$o/done
ESU_LOT=$lot python demo.py task.py ~/esu/$o --mode $mode "$@" > ~/esu/$o/log.txt 2>&1
echo $? > ~/esu/$o/done
