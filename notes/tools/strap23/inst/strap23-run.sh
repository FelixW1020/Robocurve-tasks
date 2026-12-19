#!/bin/bash
# usage: strap23-run.sh name steps policy [VAR=value ...]   policy: yam_scripted (plays task.demo(); free) or dream (Dream-1 credit)
source /data/IsaacLab-Arena/yam.env
name=$1; steps=$2; policy=${3:-yam_scripted}; shift 3
if [ "$policy" = dream ]; then set -a; source ~/.dreamlabs/credentials; set +a; fi
for kv in "$@"; do export "$kv"; done
cd ~/strap23/task
instruction=$(python -c "import task; print(task.INSTRUCTION)" 2>/dev/null | tail -1)
mkdir -p ~/strap23/runs; rm -rf ~/strap23/runs/$name ~/strap23/runs/$name.done && mkdir -p ~/strap23/runs/$name
log=~/strap23/runs/$name.log
echo "== queued $(date -u +%T) steps $steps policy $policy env $*" > $log
while [ "$(pgrep -fc "^python -u demo.py|^python demo.py|^python -u probe|bin/inspect-robots run")" -ge 2 ]; do sleep 4; done
echo "== start $(date -u +%T)" >> $log
inspect-robots run --embodiment yam_arena --policy $policy \
  -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=${CAM_W:-320} -E cam_height=${CAM_H:-176} \
  --instruction "$instruction" \
  --scorer task_score --max-steps $steps --log-dir ~/strap23/runs/$name --no-live-log --store-frames >> $log 2>&1
echo "== end $(date -u +%T) exit $?" >> $log
python ~/strap23/strap23-sum.py $name >> $log 2>&1
touch ~/strap23/runs/$name.done
