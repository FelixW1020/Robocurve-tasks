#!/bin/bash
# evidence, never more than two simulator processes of this task at once: the demo on both layouts (recorded), Dream-1
# (a 200-step test, then one full run if the test went through), the control runs, and the offline checks in the
# simulator's Python
rm -f ~/cards/q.done
~/cards-dream.sh dream200 200 A &
~/cards-run.sh A A full --max-steps 1000 --cam 640x352 --trace-every 2
wait
if [ "$(cat ~/cards/dream200/exit 2>/dev/null)" = "0" ] && grep -q "task_score" ~/cards/dream200.log && ! grep -qE "Traceback" ~/cards/dream200.log; then
  ~/cards-dream.sh dream 1000 A &
else
  echo "dream test did not go through: full run not started" > ~/cards/dream.skipped
fi
~/cards-run.sh B B full --max-steps 1000 --cam 640x352 --trace-every 2
~/cards-run.sh c_order A order --max-steps 800 --no-record
~/cards-run.sh c_skip A skip --max-steps 620 --no-record
wait
~/cards-run.sh c_double A double --max-steps 330 --no-record &
~/cards-run.sh c_heap A heap --max-steps 330 --no-record
wait
~/cards-run.sh c_one A one --max-steps 440 --no-record &
~/cards-run.sh c_still A still --max-steps 200 --no-record
wait
source /data/IsaacLab-Arena/yam.env
cd ~/deal-playing-cards-off-a-deck && python -m pytest -q test_scoring.py > ~/cards/pytest.txt 2>&1
rm -rf ~/deal-playing-cards-off-a-deck/__pycache__ ~/deal-playing-cards-off-a-deck/.pytest_cache
touch ~/cards/q.done
