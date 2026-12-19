#!/bin/bash
# usage: cards-dream.sh name steps [lot]   (the key is read from the instance's own credentials file and never printed)
source /data/IsaacLab-Arena/yam.env
set -a; source ~/.dreamlabs/credentials; set +a
cd ~/deal-playing-cards-off-a-deck
name=$1; steps=$2; export CARDS_LOT=${3:-A}
rm -rf ~/cards/$name && mkdir -p ~/cards/$name
echo "== start $(date -u +%T) steps $steps" > ~/cards/$name.log
inspect-robots run --embodiment yam_arena --policy dream \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
  --instruction "$(python3 -c "import re;print(re.search(r'INSTRUCTION = \(([^)]*)\)', open('task.py').read(), re.S).group(1).replace('\"','').replace('\n','').replace('               ',''))")" \
  --scorer task_score --max-steps $steps --log-dir ~/cards/$name --no-live-log --store-frames >> ~/cards/$name.log 2>&1
rc=$?
echo "== end $(date -u +%T) exit $rc" >> ~/cards/$name.log
echo $rc > ~/cards/$name/exit
touch ~/cards/$name/done
