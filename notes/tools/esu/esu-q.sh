#!/bin/bash
# final evidence runs, two at a time
rm -f ~/esu/q.done
~/esu-run.sh b2 B full --max-steps 520 --cam 640x352 & sleep 45
~/esu-run.sh c3 A pinch --max-steps 400 & wait
~/esu-run.sh t2 A tray --max-steps 480 & sleep 45
~/esu-run.sh s1 A still --max-steps 300 & wait
source /data/IsaacLab-Arena/yam.env
cd ~/holster-an-electrosurgical-pencil && python -m pytest -q test_scoring.py > ~/esu/pytest.txt 2>&1
rm -rf ~/holster-an-electrosurgical-pencil/__pycache__ ~/holster-an-electrosurgical-pencil/.pytest_cache
touch ~/esu/q.done
