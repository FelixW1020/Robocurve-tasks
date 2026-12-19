#!/bin/bash
# dream.sh <out> <steps>: one Dream-1 run of the task (CPU PhysX), then its videos; writes a done file
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/obox/task
o=$1; steps=$2
mkdir -p ~/obox/$o; rm -f ~/obox/$o/done
INSTRUCTION=$(python -c 'import json; print(json.load(open("task.json"))["instruction"])')
PYTHONDONTWRITEBYTECODE=1 inspect-robots run --embodiment yam_arena --policy dream -E task=task.py -E device=cpu -E object_jitter=0 \
  -E control_hz=20 -E cam_width=320 -E cam_height=176 --instruction "$INSTRUCTION" --scorer task_score \
  --max-steps $steps --log-dir ~/obox/$o --no-live-log --store-frames > ~/obox/$o/log.txt 2>&1
inspect-robots video ~/obox/$o/adhoc_*.json --out ~/obox/$o/video >> ~/obox/$o/log.txt 2>&1
echo $? > ~/obox/$o/done
