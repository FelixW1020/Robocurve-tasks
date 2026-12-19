#!/bin/bash
# xfer-run.sh <out> <lot> <mode> [demo args]: run the transfer-forceps demo; done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/move-sterile-items-with-transfer-forceps
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/xfer/$o; rm -f ~/xfer/$o/done
XFER_LOT=$lot python demo.py task.py ~/xfer/$o --mode $mode "$@" > ~/xfer/$o/log.txt 2>&1
echo $? > ~/xfer/$o/done
