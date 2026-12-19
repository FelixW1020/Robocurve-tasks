#!/bin/bash
# usage: esu2-dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/esu2-task
name=$1; steps=$2; export ESU_LOT=${3:-A}
rm -rf ~/esu2/$name && mkdir -p ~/esu2/$name
echo "== start $(date -u +%T) steps $steps" > ~/esu2/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "The surgeon has finished with the electrosurgical pencil for now. Put it away." \
  --scorer task_score --max-steps $steps --log-dir ~/esu2/$name --no-live-log --store-frames >> ~/esu2/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/esu2/$name.log
touch ~/esu2/$name/done
