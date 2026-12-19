#!/bin/bash
# the control runs, two at a time, then the offline checks in the simulator's Python
rm -f ~/cards/q2.done
~/cards-run.sh c_order A order --max-steps 800 --no-record &
~/cards-run.sh c_skip A skip --max-steps 620 --no-record
~/cards-run.sh c_double A double --max-steps 330 --no-record &
~/cards-run.sh c_heap A heap --max-steps 330 --no-record
wait
~/cards-run.sh c_one A one --max-steps 440 --no-record &
~/cards-run.sh c_still A still --max-steps 200 --no-record
wait
source /data/IsaacLab-Arena/yam.env
cd ~/deal-playing-cards-off-a-deck && python -m pytest -q test_scoring.py > ~/cards/pytest.txt 2>&1
rm -rf ~/deal-playing-cards-off-a-deck/__pycache__ ~/deal-playing-cards-off-a-deck/.pytest_cache
touch ~/cards/q2.done
