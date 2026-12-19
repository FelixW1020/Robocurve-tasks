#!/bin/bash
# usage: shade-dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/fit-a-lampshade-on-a-table-lamp
name=$1; steps=$2; export SHADE_LOT=${3:-A}
rm -rf ~/shade/$name && mkdir -p ~/shade/$name
echo "== start $(date -u +%T) steps $steps" > ~/shade/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "Put the shade on the lamp." \
  --scorer task_score --max-steps $steps --log-dir ~/shade/$name --no-live-log --store-frames >> ~/shade/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/shade/$name.log
touch ~/shade/$name/done
