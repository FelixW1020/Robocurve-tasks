#!/bin/bash
# go.sh <out> <lot> <mode> [demo args] : sync, start one run on the instance (env BOX_START/BOX_SKIP are passed), wait for it, print the tail
./sync.sh 2>/dev/null
o=$1
ssh yam-eval-launchable-5a3064 "BOX_START='${BOX_START}' BOX_SKIP='${BOX_SKIP}' BOX_SET='${BOX_SET}' nohup setsid ~/box22/inst/run.sh $* > /dev/null 2>&1 < /dev/null & disown" 2>/dev/null
until ssh yam-eval-launchable-5a3064 "test -f ~/box22/$o/done" 2>/dev/null; do sleep 8; done
ssh yam-eval-launchable-5a3064 "echo exit \$(cat ~/box22/$o/done); grep -E 'Error|Traceback' -A 6 ~/box22/$o/log.txt | tail -12; tail -1 ~/box22/$o/log.txt | cut -c1-900" 2>/dev/null
