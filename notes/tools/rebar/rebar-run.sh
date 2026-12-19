#!/bin/bash
# rebar-run.sh <out> <lot> <mode> [demo args]: run the rebar-cap demo; done file when finished
source /data/IsaacLab-Arena/yam.env
cd ~/cap-exposed-rebar-stubs
o=$1; lot=${2:-A}; mode=${3:-full}; shift 3
mkdir -p ~/rebar/$o; rm -f ~/rebar/$o/done
REBAR_LOT=$lot python demo.py task.py ~/rebar/$o --mode $mode "$@" > ~/rebar/$o/log.txt 2>&1
echo $? > ~/rebar/$o/done
