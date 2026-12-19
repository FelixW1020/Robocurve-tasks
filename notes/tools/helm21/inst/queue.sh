#!/bin/bash
# queue.sh: after a 1.0 on A, run B, then the controls, one after another
cd ~/helm21
./run.sh B B full --max-steps 1650
./run.sh c_still A still --max-steps 200
./run.sh c_held A held --max-steps 620
./run.sh c_askew A askew --max-steps 700
./run.sh c_helmet A helmet --max-steps 700
./run.sh c_apart A apart --max-steps 1450
./run.sh c_hold A hold --max-steps 1520
touch ~/helm21/queue.done
