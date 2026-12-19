#!/bin/bash
# cards-run.sh <out> <lot> <mode> [demo args]: run the demo; done file when finished. CARDS_* in the environment pass through.
source /data/IsaacLab-Arena/yam.env
cd ~/deal-playing-cards-off-a-deck
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/cards/$o; rm -f ~/cards/$o/done
CARDS_LOT=$lot python demo.py task.py ~/cards/$o --mode $mode "$@" > ~/cards/$o/log.txt 2>&1
echo $? > ~/cards/$o/done
