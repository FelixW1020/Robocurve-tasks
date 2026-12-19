#!/bin/bash
# usage: chain-dream.sh name steps [lot]   (the key is read from the instance's own credentials file and never printed)
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/fasten-and-release-a-door-security-chain
name=$1; steps=$2; export CHAIN_LOT=${3:-A}
rm -rf ~/chain/$name && mkdir -p ~/chain/$name
echo "== start $(date -u +%T) steps $steps" > ~/chain/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "Put the door chain on, pull the door open as far as the chain lets it, push the door shut, then take the chain off and park its end back in the holder." \
  --scorer task_score --max-steps $steps --log-dir ~/chain/$name --no-live-log --store-frames >> ~/chain/$name.log 2>&1
rc=$?
echo "== end $(date -u +%T) exit $rc" >> ~/chain/$name.log
echo $rc > ~/chain/$name/exit
touch ~/chain/$name/done
