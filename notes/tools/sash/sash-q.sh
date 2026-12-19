#!/bin/bash
# On the instance: the final evidence set for the sash task, on whatever is in ~/sash-task. Results in ~/sash/final/.
# Two waves of three simulator runs, then the offline tests in the simulator's Python. ~/sash/final.done at the end.
rm -rf ~/sash/final ~/sash/final.done; mkdir -p ~/sash/final
run() { ~/sash-run.sh "$@" > /dev/null 2>&1; }
( run final/A full --cam 640x352 ) & ( SASH_LOT=B run final/B full --cam 640x352 ) & ( run final/c_gentle gentle --max-steps 700 ) & wait
( run final/c_still still --max-steps 300 ) & ( run final/c_onehand onehand --max-steps 600 ) & ( run final/c_oneside oneside --max-steps 600 ) & wait
source /data/IsaacLab-Arena/yam.env
cd ~/sash-task
( python -m pytest -q test_scoring.py 2>&1 | tail -3; SASH_LOT=B python -m pytest -q test_scoring.py 2>&1 | tail -2 ) > ~/sash/final/pytest.txt
rm -rf ~/sash-task/__pycache__ ~/sash-task/.pytest_cache
md5sum ~/sash-task/*.py ~/sash-task/task.json > ~/sash/final/md5.txt
touch ~/sash/final.done
