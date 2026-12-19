#!/bin/bash
# the evidence set: demo A and B with video, then the controls (three at a time)
cd ~/box22/inst
./run.sh ev/A A full --max-steps 4000 --cam 640x352 &
./run.sh ev/B B full --max-steps 4000 --cam 640x352 &
./run.sh ev/controls/still A still --max-steps 400 --no-record &
wait
./run.sh ev/controls/noprebreak A noprebreak --max-steps 4000 --no-record &
./run.sh ev/controls/notabs A notabs --max-steps 4000 --no-record &
./run.sh ev/controls/lock A lock --max-steps 4000 --no-record &
wait
./run.sh ev/controls/noflap A noflap --max-steps 4000 --no-record &
./run.sh ev/controls/held A held --max-steps 4000 --no-record &
./run.sh ev/setup A still --max-steps 5 --cam 640x352 &
wait
touch ~/box22/ev/batchA.done
