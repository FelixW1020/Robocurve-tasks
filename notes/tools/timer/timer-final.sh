#!/bin/bash
# final runs on the finished code, two simulator processes at a time: both layouts, then (only if both demos
# reach full score) Dream-1's 200-step test and one full run beside the controls, then the bench check and pytest.
rm -f ~/timer/final.done
for o in A B onehand direct still stops dtest dream; do rm -rf ~/timer/$o ~/timer/$o.log; done
~/timer-run.sh B B full --max-steps 1000 --cam 640x352 & sleep 45
~/timer-run.sh A A full --max-steps 1000 --cam 640x352 & wait
ok=$(python3 -c "
import json
print('yes' if all(json.load(open('/home/ubuntu/timer/%s/result.json' % l))['success'] for l in 'AB') else 'no')" 2>/dev/null)
echo "demos full score: $ok" > ~/timer/final.log
if [ "$ok" = "yes" ]; then
  ~/timer-dream.sh dtest 200 A & sleep 45
  ~/timer-run.sh onehand A onehand --max-steps 950 & wait
  if ls ~/timer/dtest/*.json >/dev/null 2>&1; then
    ~/timer-dream.sh dream 1800 A & sleep 45
    ~/timer-run.sh direct A direct --max-steps 1800 --hold 56 & wait
    source /data/IsaacLab-Arena/yam.env
    inspect-robots video ~/timer/dream/*.json --out ~/timer/dream/video >> ~/timer/final.log 2>&1
  else
    echo "dream test left no result: full run not started" >> ~/timer/final.log
    ~/timer-run.sh direct A direct --max-steps 1800 --hold 56
  fi
  ~/timer-run.sh still A still --max-steps 300 & sleep 45
  TIMER_BENCH=1 ~/timer-run.sh stops A onehand --bites 3 --max-steps 1250 --no-record & wait
fi
source /data/IsaacLab-Arena/yam.env
cd ~/set-a-wind-up-kitchen-timer && python -m pytest -q test_scoring.py -p no:cacheprovider > ~/timer/pytest.txt 2>&1
rm -rf ~/set-a-wind-up-kitchen-timer/__pycache__ ~/set-a-wind-up-kitchen-timer/.pytest_cache
touch ~/timer/final.done
