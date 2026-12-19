#!/bin/bash
# usage (on the instance): sash-dream.sh name steps [lot]. One Dream-1 run of the sash task; ~/sash/<name>/done at the end.
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/sash-task
name=$1; steps=$2; export SASH_LOT=${3:-A}
rm -rf ~/sash/$name && mkdir -p ~/sash/$name
echo "== start $(date -u +%T) steps $steps" > ~/sash/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "The window's lower sash has been tilted in for cleaning. Put it back up in the window frame so that it latches." \
  --scorer task_score --max-steps $steps --log-dir ~/sash/$name --no-live-log --store-frames >> ~/sash/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/sash/$name.log
touch ~/sash/$name/done
