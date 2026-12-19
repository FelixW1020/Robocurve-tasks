#!/bin/bash
# usage: rebar-dream.sh name steps [lot]
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/cap-exposed-rebar-stubs
name=$1; steps=$2; export REBAR_LOT=${3:-A}
rm -rf ~/rebar/$name && mkdir -p ~/rebar/$name
echo "== start $(date -u +%T) steps $steps" > ~/rebar/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "The crew is about to start work around this footing. Make the rebar safe." \
  --scorer task_score --max-steps $steps --log-dir ~/rebar/$name --no-live-log --store-frames >> ~/rebar/$name.log 2>&1
echo "== end $(date -u +%T) exit $?" >> ~/rebar/$name.log
touch ~/rebar/$name/done
