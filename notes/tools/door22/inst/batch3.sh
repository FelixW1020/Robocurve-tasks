#!/bin/bash
cd ~/door22
while [ ! -f ~/door22/batch2.done ]; do sleep 5; done
./run.sh c_held2 A held
touch ~/door22/batch3.done
