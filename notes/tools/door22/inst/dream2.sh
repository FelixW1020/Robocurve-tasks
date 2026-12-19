#!/bin/bash
# usage: dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/door22/task
name=$1; steps=$2; export DOOR_LOT=${3:-A}
rm -rf ~/door22/rev1/$name && mkdir -p ~/door22/rev1/$name
echo "== start $(date -u +%T) steps $steps" > ~/door22/rev1/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "Lock this trailer door: swing the lock rod's handle in until it is flat against the door, drop it into its hasp, and flip the hasp's keeper down over it. Then let go." \
  --scorer task_score --max-steps $steps --log-dir ~/door22/rev1/$name --no-live-log --store-frames >> ~/door22/rev1/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/door22/rev1/$name.log
touch ~/door22/rev1/$name/done
