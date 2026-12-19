#!/bin/bash
# evidence runs for the knife edge-guard task, two at a time
rm -f ~/guard/q.done
~/guard-run.sh a1 A full --max-steps 1000 --cam 640x352 & sleep 50
~/guard-run.sh b1 B full --max-steps 1000 --cam 640x352 & wait
~/guard-run.sh h1 A half --max-steps 1000 & sleep 50
~/guard-run.sh sh1 A shallow --max-steps 1000 & wait
~/guard-run.sh bl1 A blade --max-steps 330 & sleep 50
~/guard-run.sh st1 A still --max-steps 300 & wait
source /data/IsaacLab-Arena/yam.env
cd ~/fit-an-edge-guard-on-a-chefs-knife && python -m pytest -q test_scoring.py -p no:cacheprovider > ~/guard/pytest.txt 2>&1
rm -rf ~/fit-an-edge-guard-on-a-chefs-knife/__pycache__ ~/fit-an-edge-guard-on-a-chefs-knife/.pytest_cache
touch ~/guard/q.done
