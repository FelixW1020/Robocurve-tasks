#!/bin/bash
# usage: mint-dream.sh name steps [lot]   (the key is read from the instance's own credentials file and never printed)
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/shake-two-mints-out-of-a-flip-top-box
name=$1; steps=$2; export MINT_LOT=${3:-A}
rm -rf ~/mint/$name && mkdir -p ~/mint/$name
echo "== start $(date -u +%T) steps $steps" > ~/mint/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "Shake two mints out of the mint box into the dish, then close the box and put it back on the table." \
  --scorer task_score --max-steps $steps --log-dir ~/mint/$name --no-live-log --store-frames >> ~/mint/$name.log 2>&1
rc=$?
echo "== end $(date -u +%T) exit $rc" >> ~/mint/$name.log
echo $rc > ~/mint/$name/exit
touch ~/mint/$name/done
