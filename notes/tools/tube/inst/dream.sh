#!/bin/bash
# usage: dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/tube/task
name=$1; steps=$2; export TUBE_LOT=${3:-A}
rm -rf ~/tube/$name && mkdir -p ~/tube/$name
echo "== start $(date -u +%T) steps $steps" > ~/tube/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "Send this prescription vial to the ward by tube: put it in the carrier, swing the carrier's lid shut until it catches, then push the carrier up into the station's send tube until the station takes it, and let go." \
  --scorer task_score --max-steps $steps --log-dir ~/tube/$name --no-live-log --store-frames >> ~/tube/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/tube/$name.log
touch ~/tube/$name/done
