#!/bin/bash
# evidence runs, two at a time
rm -f ~/ball/q.done
~/ball-run.sh A A full --max-steps 1800 --cam 640x352 & sleep 50
~/ball-run.sh B B full --max-steps 1800 --cam 640x352 & wait
~/ball-run.sh guess A guess --max-steps 700 & sleep 50
~/ball-run.sh guessB B guess --max-steps 700 & wait
~/ball-run.sh half A half --max-steps 1000 & sleep 50
~/ball-run.sh still A still --max-steps 300 & wait
source /data/IsaacLab-Arena/yam.env
cd ~/find-the-dead-tennis-balls-by-their-bounce && python -m pytest -q test_scoring.py > ~/ball/pytest.txt 2>&1
rm -rf ~/find-the-dead-tennis-balls-by-their-bounce/__pycache__ ~/find-the-dead-tennis-balls-by-their-bounce/.pytest_cache
touch ~/ball/q.done
