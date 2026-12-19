#!/bin/bash
# after batch1: the setup pictures, then Dream-1 (a 200-step test, then the full run) and its videos
cd ~/door22
while [ ! -f ~/door22/batch1.done ]; do sleep 5; done
./run.sh setup_top A still --max-steps 5 --cam 640x352
./run.sh setup_look A look --cam 640x352
./dream.sh dream200 200 A
if grep -q "exit 0" ~/door22/dream200.log; then
  ./dream.sh dream 900 A
  source /data/IsaacLab-Arena/yam.env
  inspect-robots video ~/door22/dream/adhoc_*.json --out ~/door22/dream/video > ~/door22/dream_video.log 2>&1
fi
touch ~/door22/batch2.done
