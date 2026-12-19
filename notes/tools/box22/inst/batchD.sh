#!/bin/bash
# Dream-1: a 200-step test, then the full run and its videos
cd ~/box22/inst
./dream.sh dream200 200 A
if grep -q "exit 0" ~/box22/ev/dream200.log; then
  ./dream.sh dream 4000 A
  source /data/IsaacLab-Arena/yam.env
  inspect-robots video ~/box22/ev/dream/adhoc_*.json --out ~/box22/ev/dream/video > ~/box22/ev/dream_video.log 2>&1
fi
touch ~/box22/ev/batchD.done
