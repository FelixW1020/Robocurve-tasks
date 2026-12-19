#!/bin/bash
# evidence on the final code, never more than two simulator processes of this task at once: the demo on both
# layouts (recorded), the control runs, and the offline checks in the simulator's Python. (Dream-1 was run once
# before, by chain-dream.sh: a 200-step test and one full run; it does not depend on demo.py.)
rm -f ~/chain/q.done
~/chain-run.sh A A full --max-steps 2400 --cam 640x352 &
~/chain-run.sh B B full --max-steps 2400 --cam 640x352
wait
~/chain-run.sh c_on A on --max-steps 2400 --no-record &
~/chain-run.sh c_open A open --max-steps 2400 --no-record
wait
~/chain-run.sh c_nopull A nopull --max-steps 2400 --no-record &
~/chain-run.sh c_hang A hang --max-steps 2400 --no-record
wait
~/chain-run.sh c_still A still --max-steps 300 --no-record
source /data/IsaacLab-Arena/yam.env
cd ~/fasten-and-release-a-door-security-chain && python -m pytest -q test_scoring.py > ~/chain/pytest.txt 2>&1
rm -rf ~/fasten-and-release-a-door-security-chain/__pycache__ ~/fasten-and-release-a-door-security-chain/.pytest_cache
touch ~/chain/q.done
