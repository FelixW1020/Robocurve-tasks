#!/bin/bash
# cleco-run.sh <out> <lot> <mode> [demo args]: run the demo; done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/pin-two-drilled-sheets-with-cleco-fasteners
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/cleco/$o; rm -f ~/cleco/$o/done
CLECO_LOT=$lot python demo.py task.py ~/cleco/$o --mode $mode "$@" > ~/cleco/$o/log.txt 2>&1
echo $? > ~/cleco/$o/done
