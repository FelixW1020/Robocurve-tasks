#!/bin/bash
# usage: dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/box22/task
name=$1; steps=$2; export BOX_LOT=${3:-A}
rm -rf ~/box22/ev/$name && mkdir -p ~/box22/ev/$name
echo "== start $(date -u +%T) steps $steps" > ~/box22/ev/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "Fold this pizza box from its flat blank and close it: lock the front wall over the side walls' tabs, then shut the lid with all three of its flaps inside. Leave the closed box on the board and let go." \
  --scorer task_score --max-steps $steps --log-dir ~/box22/ev/$name --no-live-log --store-frames >> ~/box22/ev/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/box22/ev/$name.log
touch ~/box22/ev/$name/done
