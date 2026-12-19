#!/bin/bash
# usage: dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/foot/task
name=$1; steps=$2; export FOOT_LOT=${3:-A}
rm -rf ~/foot/$name && mkdir -p ~/foot/$name
echo "== start $(date -u +%T) steps $steps" > ~/foot/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "The resident manikin has just been seated in the wheelchair. Fold both footplates down and put its feet on them, then let go." \
  --scorer task_score --max-steps $steps --log-dir ~/foot/$name --no-live-log --store-frames >> ~/foot/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/foot/$name.log
touch ~/foot/$name/done
