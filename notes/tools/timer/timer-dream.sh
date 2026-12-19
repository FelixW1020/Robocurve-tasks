#!/bin/bash
# usage: timer-dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/set-a-wind-up-kitchen-timer
name=$1; steps=$2; export TIMER_LOT=${3:-A}
rm -rf ~/timer/$name && mkdir -p ~/timer/$name
echo "== start $(date -u +%T) steps $steps" > ~/timer/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "Set the kitchen timer for 10 minutes." \
  --scorer task_score --max-steps $steps --log-dir ~/timer/$name --no-live-log --store-frames >> ~/timer/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/timer/$name.log
touch ~/timer/$name/done
