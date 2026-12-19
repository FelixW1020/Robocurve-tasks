#!/bin/bash
# guard-run.sh <out> <lot> <mode> [demo args]: run the knife edge-guard demo; done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/fit-an-edge-guard-on-a-chefs-knife
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/guard/$o; rm -f ~/guard/$o/done
GUARD_LOT=$lot python demo.py task.py ~/guard/$o --mode $mode "$@" > ~/guard/$o/log.txt 2>&1
echo $? > ~/guard/$o/done
