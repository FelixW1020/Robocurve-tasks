#!/bin/bash
cd ~/door22
./run.sh b1 B full
./run.sh c_cam A cam
./run.sh c_nolift A nolift
./run.sh c_seat A seat
./run.sh c_held A held
./run.sh c_false A false
./run.sh c_still A still --no-record
./run.sh look A look
touch ~/door22/batch1.done
