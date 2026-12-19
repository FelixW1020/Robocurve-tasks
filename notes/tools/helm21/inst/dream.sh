#!/bin/bash
# usage: dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/helm21/task
name=$1; steps=$2; export HELM_LOT=${3:-A}
rm -rf ~/helm21/$name && mkdir -p ~/helm21/$name
echo "== start $(date -u +%T) steps $steps" > ~/helm21/$name.log
while [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -gt 38000 ]; do sleep 30; done
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "Put the bike helmet on the head and fasten its chin buckle." \
  --scorer task_score --max-steps $steps --log-dir ~/helm21/$name --no-live-log --store-frames >> ~/helm21/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/helm21/$name.log
touch ~/helm21/$name/done
