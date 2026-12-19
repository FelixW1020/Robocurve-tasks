#!/bin/bash
# evidence, never more than two simulator processes at once: the demo on both layouts, the control runs, Dream-1
# (a 200-step test, then one full run if the test went through), and the offline checks in the simulator's Python
while pgrep -f "demo.py task.py /home/ubuntu/mint/x" > /dev/null; do sleep 3; done
rm -f ~/mint/q.done
~/mint-dream.sh dream200 200 A &
~/mint-run.sh A A full --max-steps 1500 --cam 640x352
wait
if [ "$(cat ~/mint/dream200/exit 2>/dev/null)" = "0" ] && ! grep -qiE "refus|credit|quota|unauthor|forbidden|401|403|429|Traceback" ~/mint/dream200.log; then
  ~/mint-dream.sh dream 1500 A &
else
  echo "dream test did not go through: full run not started" > ~/mint/dream.skipped
fi
~/mint-run.sh B B full --max-steps 1500 --cam 640x352
~/mint-run.sh c_long A long --max-steps 1500
~/mint-run.sh c_pour A pour --max-steps 1500
~/mint-run.sh c_short A short --max-steps 1500
~/mint-run.sh c_open A open --max-steps 1500
~/mint-run.sh c_still A still --max-steps 300
source /data/IsaacLab-Arena/yam.env
cd ~/shake-two-mints-out-of-a-flip-top-box && python -m pytest -q test_scoring.py > ~/mint/pytest.txt 2>&1
rm -rf ~/shake-two-mints-out-of-a-flip-top-box/__pycache__ ~/shake-two-mints-out-of-a-flip-top-box/.pytest_cache
wait
touch ~/mint/q.done
