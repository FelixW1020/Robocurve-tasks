#!/bin/bash
# evidence, never more than two simulator processes of this task at once: the demo on both layouts, the control runs,
# Dream-1 (a 200-step test, then one full run if the test went through), and the offline checks in the simulator's Python
rm -f ~/drone/q.done
~/drone-dream.sh dream200 200 A &
~/drone-run.sh A A full --max-steps 3000 --cam 640x352
wait
if [ "$(cat ~/drone/dream200/exit 2>/dev/null)" = "0" ] && ! grep -qiE "refus|credit|quota|unauthor|forbidden|401|403|429|Traceback" ~/drone/dream200.log; then
  ~/drone-dream.sh dream 3000 A &
else
  echo "dream test did not go through: full run not started" > ~/drone/dream.skipped
fi
~/drone-run.sh B B full --max-steps 3000 --cam 640x352
wait
~/drone-run.sh c_short A short --max-steps 3000 --no-record &
~/drone-run.sh c_tilted A tilted --max-steps 3000 --no-record
wait
~/drone-run.sh c_down A down --max-steps 3000 --no-record &
~/drone-run.sh c_level_only A level_only --max-steps 3000 --no-record
wait
~/drone-run.sh c_off_pad A off_pad --max-steps 3000 --no-record &
~/drone-run.sh c_still A still --max-steps 300 --no-record
wait
source /data/IsaacLab-Arena/yam.env
cd ~/calibrate-a-drones-compass-by-turning-it && python -m pytest -q test_scoring.py > ~/drone/pytest.txt 2>&1
rm -rf ~/calibrate-a-drones-compass-by-turning-it/__pycache__ ~/calibrate-a-drones-compass-by-turning-it/.pytest_cache
touch ~/drone/q.done
