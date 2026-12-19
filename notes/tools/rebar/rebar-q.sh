#!/bin/bash
# evidence runs, two at a time
rm -f ~/rebar/q.done
~/rebar-run.sh A A full --max-steps 1250 --cam 640x352 & sleep 50
~/rebar-run.sh B B full --max-steps 1250 --cam 640x352 & wait
~/rebar-run.sh perch A perch --max-steps 1250 & sleep 50
~/rebar-run.sh mushroom A mushroom --max-steps 1250 & wait
~/rebar-run.sh still A still --max-steps 300
source /data/IsaacLab-Arena/yam.env
cd ~/cap-exposed-rebar-stubs && python -m pytest -q test_scoring.py > ~/rebar/pytest.txt 2>&1
rm -rf ~/cap-exposed-rebar-stubs/__pycache__ ~/cap-exposed-rebar-stubs/.pytest_cache
touch ~/rebar/q.done
