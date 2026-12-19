#!/bin/bash
# salt-run.sh <out> <lot> <mode> [demo args]: run the demo; done file when finished. SALT_PLAN / SALT_PLAN_L / SALT_PLAN_R override the plan.
source /data/IsaacLab-Arena/yam.env
cd ~/salt-an-icy-walkway-with-a-hand-scoop
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/salt22/$o; rm -f ~/salt22/$o/done
SALT_LOT=$lot python demo.py task.py ~/salt22/$o --mode $mode "$@" > ~/salt22/$o/log.txt 2>&1
echo $? > ~/salt22/$o/done
