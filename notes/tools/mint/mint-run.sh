#!/bin/bash
# mint-run.sh <out> <lot> <mode> [demo args]: run the demo; done file when finished. MINT_POUR in the environment overrides the strokes.
source /data/IsaacLab-Arena/yam.env
cd ~/shake-two-mints-out-of-a-flip-top-box
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/mint/$o; rm -f ~/mint/$o/done
MINT_LOT=$lot python demo.py task.py ~/mint/$o --mode $mode "$@" > ~/mint/$o/log.txt 2>&1
echo $? > ~/mint/$o/done
