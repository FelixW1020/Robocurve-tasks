#!/bin/bash
# usage: xfer-dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/move-sterile-items-with-transfer-forceps
name=$1; steps=$2; export XFER_LOT=${3:-A}
rm -rf ~/xfer/$name && mkdir -p ~/xfer/$name
echo "== start $(date -u +%T) steps $steps" > ~/xfer/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "$(python -c "import sys; sys.path.insert(0,'.'); from yam_arena import task_file; print(task_file.load('task.py').module.INSTRUCTION)")" \
  --scorer task_score --max-steps $steps --log-dir ~/xfer/$name --no-live-log --store-frames >> ~/xfer/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/xfer/$name.log
touch ~/xfer/$name/done
