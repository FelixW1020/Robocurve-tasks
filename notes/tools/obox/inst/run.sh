#!/bin/bash
# run.sh <out> <mode> [demo args]: run the old-work box demo in a mode (full|box|pullout|still); writes a done file
source /data/IsaacLab-Arena/yam.env
cd ~/obox/task
o=$1; mode=${2:-full}; shift 2
mkdir -p ~/obox/$o; rm -f ~/obox/$o/done
DEMO_MODE=$mode PYTHONDONTWRITEBYTECODE=1 python demo.py task.py ~/obox/$o "$@" > ~/obox/$o/log.txt 2>&1
echo $? > ~/obox/$o/done
