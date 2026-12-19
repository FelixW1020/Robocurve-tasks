#!/bin/bash
# final evidence runs, two at a time
rm -f ~/timer/q.done
~/timer-run.sh B B full --max-steps 1000 --cam 640x352 & sleep 45
~/timer-run.sh A A full --max-steps 1000 --cam 640x352 & wait
~/timer-run.sh onehand A onehand --max-steps 950 & sleep 45
~/timer-run.sh direct A direct --max-steps 1800 --hold 56 & wait
~/timer-run.sh still A still --max-steps 300 & sleep 45
TIMER_BENCH=1 ~/timer-run.sh stops A onehand --bites 3 --max-steps 1250 --no-record & wait
source /data/IsaacLab-Arena/yam.env
cd ~/set-a-wind-up-kitchen-timer && python -m pytest -q test_scoring.py -p no:cacheprovider > ~/timer/pytest.txt 2>&1
rm -rf ~/set-a-wind-up-kitchen-timer/__pycache__ ~/set-a-wind-up-kitchen-timer/.pytest_cache
touch ~/timer/q.done
