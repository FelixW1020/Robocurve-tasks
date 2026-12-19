#!/bin/bash
# worker 2: the short controls, the setup picture, then Dream-1 (200 steps, then the run limit) and its videos
cd ~/box22/inst
./run.sh ev/controls/still A still --max-steps 400 --no-record
./run.sh ev/controls/lock A lock --max-steps 4000 --no-record
./run.sh ev/controls/noprebreak A noprebreak --max-steps 4000 --no-record
./run.sh ev/controls/notabs A notabs --max-steps 4000 --no-record
./run.sh ev/setup A still --max-steps 5 --cam 640x352
./dream.sh dream200 200 A
if grep -q "exit 0" ~/box22/ev/dream200.log; then
  ./dream.sh dream 4000 A
  source /data/IsaacLab-Arena/yam.env
  inspect-robots video ~/box22/ev/dream/adhoc_*.json --out ~/box22/ev/dream/video > ~/box22/ev/dream_video.log 2>&1
fi
touch ~/box22/ev/q2.done
