#!/bin/bash
# worker 1: layout B recorded, then the flap-left-out control
cd ~/box22/inst
./run.sh ev/B B full --max-steps 4000 --cam 640x352
./run.sh ev/controls/noflap A noflap --max-steps 4000 --no-record
touch ~/box22/ev/q1.done
