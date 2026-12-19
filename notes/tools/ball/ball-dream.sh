#!/bin/bash
# usage: ball-dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/find-the-dead-tennis-balls-by-their-bounce
name=$1; steps=$2; export BALL_LOT=${3:-A}
rm -rf ~/ball/$name && mkdir -p ~/ball/$name
echo "== start $(date -u +%T) steps $steps" > ~/ball/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "Two of these four tennis balls have gone flat. Find them by their bounce: put the two flat ones in the grey bin and the two good ones in the blue box." \
  --scorer task_score --max-steps $steps --log-dir ~/ball/$name --no-live-log --store-frames >> ~/ball/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/ball/$name.log
touch ~/ball/$name/done
