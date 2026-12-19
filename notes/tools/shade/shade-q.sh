#!/bin/bash
# evidence runs, two at a time
rm -f ~/shade/q.done
~/shade-run.sh A A full --max-steps 620 --cam 640x352 & sleep 50
~/shade-run.sh B B full --max-steps 620 --cam 640x352 & wait
~/shade-run.sh drop A drop --max-steps 560 & sleep 50
~/shade-run.sh alone A alone --max-steps 600 & wait
~/shade-run.sh aside A aside --max-steps 600 & sleep 50
~/shade-run.sh low A low --max-steps 600 & wait
~/shade-run.sh still A still --max-steps 300
source /data/IsaacLab-Arena/yam.env
cd ~/fit-a-lampshade-on-a-table-lamp && python -m pytest -q test_scoring.py > ~/shade/pytest.txt 2>&1
rm -rf ~/fit-a-lampshade-on-a-table-lamp/__pycache__ ~/fit-a-lampshade-on-a-table-lamp/.pytest_cache
touch ~/shade/q.done
