#!/bin/bash
# usage: guard-dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/fit-an-edge-guard-on-a-chefs-knife
name=$1; steps=$2; export GUARD_LOT=${3:-A}
rm -rf ~/guard/$name && mkdir -p ~/guard/$name
echo "== start $(date -u +%T) steps $steps" > ~/guard/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "$(python -c "import sys; sys.path.insert(0,'.'); from yam_arena import task_file; print(task_file.load('task.py').module.INSTRUCTION)")" \
  --scorer task_score --max-steps $steps --log-dir ~/guard/$name --no-live-log --store-frames >> ~/guard/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/guard/$name.log
touch ~/guard/$name/done
