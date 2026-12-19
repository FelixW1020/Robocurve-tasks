#!/bin/bash
# timer-x.sh <name> <env assignments...>: bench check of the run-down rate with an experimental copy of the kit
source /data/IsaacLab-Arena/yam.env
name=$1; shift
mkdir -p ~/timer/x_$name; rm -f ~/timer/x_$name/done
cd ~/timer/xkit
env TIMER_BENCH=1 "$@" python demo.py task.py ~/timer/x_$name --mode onehand --bites 1 --hold 40 --max-steps 1400 --no-record > ~/timer/x_$name/log.txt 2>&1
echo $? > ~/timer/x_$name/done
