#!/bin/bash
# usage: dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/hone22/task
name=$1; steps=$2; export HONE_LOT=${3:-A}
rm -rf ~/hone22/$name && mkdir -p ~/hone22/$name
while [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -gt 30000 ]; do sleep 20; done
echo "== start $(date -u +%T) steps $steps" > ~/hone22/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "$(python -c 'import ast,sys; t=open("task.py").read(); i=t.index("INSTRUCTION = ("); j=t.index(")\n", i); print(ast.literal_eval(t[i+14:j+1]))')" \
  --scorer task_score --max-steps $steps --log-dir ~/hone22/$name --no-live-log --store-frames >> ~/hone22/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/hone22/$name.log
touch ~/hone22/$name/done
