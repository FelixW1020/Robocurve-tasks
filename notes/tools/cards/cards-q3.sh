#!/bin/bash
# after the two recorded demo runs: the one full Dream-1 run, with the control runs beside it (two control runs at a
# time), then the offline checks in the simulator's Python
rm -f ~/cards/q3.done
~/cards-dream.sh dream 1000 A &
~/cards-run.sh c_order A order --max-steps 820 --no-record &
~/cards-run.sh c_skip A skip --max-steps 640 --no-record
~/cards-run.sh c_double A double --max-steps 330 --no-record
wait %2 2>/dev/null
~/cards-run.sh c_heap A heap --max-steps 330 --no-record &
~/cards-run.sh c_still A still --max-steps 100 --no-record
wait
source /data/IsaacLab-Arena/yam.env
cd ~/deal-playing-cards-off-a-deck && python -m pytest -q test_scoring.py > ~/cards/pytest.txt 2>&1
rm -rf ~/deal-playing-cards-off-a-deck/__pycache__ ~/deal-playing-cards-off-a-deck/.pytest_cache
touch ~/cards/q3.done
