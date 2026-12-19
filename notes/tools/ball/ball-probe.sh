#!/bin/bash
# ball-probe.sh [hz]: run the physics probe
source /data/IsaacLab-Arena/yam.env
cd ~/find-the-dead-tennis-balls-by-their-bounce
mkdir -p ~/ball; rm -f ~/ball/probe.done
python ~/ball-tools/probe.py task.py ${1:-120} > ~/ball/probe.log 2>&1
echo $? > ~/ball/probe.done
