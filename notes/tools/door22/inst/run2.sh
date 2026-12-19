#!/bin/bash
# run2.sh <out> <lot> <mode> <seal N m> [demo args]: run the revised door demo under ~/door22/rev1/<out>
source /data/IsaacLab-Arena/yam.env
cd ~/door22/task
o=$1; lot=${2:-A}; mode=${3:-full}; seal=${4:-20}; shift 4
mkdir -p ~/door22/rev1/$o; rm -f ~/door22/rev1/$o/done
DOOR_SEAL=$seal DOOR_LOT=$lot python demo.py task.py ~/door22/rev1/$o --mode $mode "$@" > ~/door22/rev1/$o/log.txt 2>&1
echo $? > ~/door22/rev1/$o/done
