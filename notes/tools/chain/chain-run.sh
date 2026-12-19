#!/bin/bash
# chain-run.sh <out> <lot> <mode> [demo args]: run the demo; done file when finished.
source /data/IsaacLab-Arena/yam.env
cd ~/fasten-and-release-a-door-security-chain
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/chain/$o; rm -f ~/chain/$o/done
CHAIN_LOT=$lot python demo.py task.py ~/chain/$o --mode $mode "$@" > ~/chain/$o/log.txt 2>&1
echo $? > ~/chain/$o/done
