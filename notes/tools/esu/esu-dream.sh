#!/bin/bash
# usage: esu-dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/holster-an-electrosurgical-pencil
name=$1; steps=$2; export ESU_LOT=${3:-A}
rm -rf ~/esu/$name && mkdir -p ~/esu/$name
echo "== start $(date -u +%T) steps $steps" > ~/esu/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "The surgeon has finished with the electrosurgical pencil for now. Put it away." \
  --scorer task_score --max-steps $steps --log-dir ~/esu/$name --no-live-log --store-frames >> ~/esu/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/esu/$name.log
touch ~/esu/$name/done
