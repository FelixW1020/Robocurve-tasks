#!/bin/bash
# usage: dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/vein2/task
name=$1; steps=$2; export VEIN_LOT=${3:-A}
rm -rf ~/vein2/$name && mkdir -p ~/vein2/$name
echo "== start $(date -u +%T) steps $steps" > ~/vein2/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "$(python -c 'import sys; sys.path.insert(0, "."); from yam_arena import task_file; print(task_file.load("task.py").module.INSTRUCTION)' 2>/dev/null | tail -1)" \
  --scorer task_score --max-steps $steps --log-dir ~/vein2/$name --no-live-log --store-frames >> ~/vein2/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/vein2/$name.log
touch ~/vein2/$name/done
