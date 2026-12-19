#!/bin/bash
# clamp-dream.sh <name> <steps>: one Dream-1 run of the clamp task, layout A; log in ~/clamp/<name>.log
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/reassemble-a-sanitary-tri-clamp-joint
name=$1; steps=$2
rm -rf ~/clamp/$name && mkdir -p ~/clamp/$name
CLAMP_LOT=A inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "The line has been cleaned. Put the joint back together." \
  --scorer task_score --max-steps $steps --log-dir ~/clamp/$name --no-live-log --store-frames > ~/clamp/$name.log 2>&1
echo "== exit $?" >> ~/clamp/$name.log
date -u +%H:%M:%S > ~/clamp/$name.done
