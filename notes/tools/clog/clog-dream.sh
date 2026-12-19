#!/bin/bash
# usage: clog-dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/put-a-clog-on-a-toddler-manikin
name=$1; steps=$2; export CLOG_LOT=${3:-A}
rm -rf ~/clog/$name && mkdir -p ~/clog/$name
echo "== start $(date -u +%T) steps $steps" > ~/clog/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "Put the clog on the manikin's bare right foot, with the clog's heel strap behind the heel, then let go of the clog and the leg." \
  --scorer task_score --max-steps $steps --log-dir ~/clog/$name --no-live-log --store-frames >> ~/clog/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/clog/$name.log
touch ~/clog/$name/done
