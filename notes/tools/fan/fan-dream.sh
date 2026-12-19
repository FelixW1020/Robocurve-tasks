#!/bin/bash
# fan-dream.sh <name> <steps>: one Dream-1 run of the fan task, layout A; log in ~/fan/<name>.log
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/put-a-table-fan-back-together
name=$1; steps=$2
rm -rf ~/fan/$name && mkdir -p ~/fan/$name
FAN_LOT=A inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "Put the fan back together." \
  --scorer task_score --max-steps $steps --log-dir ~/fan/$name --no-live-log --store-frames > ~/fan/$name.log 2>&1
echo "== exit $?" >> ~/fan/$name.log
