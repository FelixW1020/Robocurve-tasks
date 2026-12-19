#!/bin/bash
# usage: drone-dream.sh name steps [lot]   (the key is read from the instance's own credentials file and never printed)
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/calibrate-a-drones-compass-by-turning-it
name=$1; steps=$2; export DRONE_LOT=${3:-A}
rm -rf ~/drone/$name && mkdir -p ~/drone/$name
echo "== start $(date -u +%T) steps $steps" > ~/drone/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "Calibrate the drone's compass: pick it up, hold it level and turn it one full turn, then hold it vertically, nose down or nose up, and turn it one full turn. Do not put it down in between. Then stand it back on its pad." \
  --scorer task_score --max-steps $steps --log-dir ~/drone/$name --no-live-log --store-frames >> ~/drone/$name.log 2>&1
rc=$?
echo "== end $(date -u +%T) exit $rc" >> ~/drone/$name.log
echo $rc > ~/drone/$name/exit
touch ~/drone/$name/done
