#!/bin/bash
# after the first queue: layout B again (its second cap moved), and the mushroom control with the shorter retreat
while [ ! -f ~/rebar/q.done ]; do sleep 10; done
rm -f ~/rebar/q2.done
~/rebar-run.sh B B full --max-steps 1250 --cam 640x352 & sleep 50
~/rebar-run.sh mushroom A mushroom --max-steps 1250 & wait
source /data/IsaacLab-Arena/yam.env
cd ~/cap-exposed-rebar-stubs && python -m pytest -q test_scoring.py > ~/rebar/pytest.txt 2>&1
rm -rf ~/cap-exposed-rebar-stubs/__pycache__ ~/cap-exposed-rebar-stubs/.pytest_cache
touch ~/rebar/q2.done
