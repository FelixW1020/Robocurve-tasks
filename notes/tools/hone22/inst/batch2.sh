#!/bin/bash
# after A and B: Dream-1 test and full run, then the controls, one after another
~/hone22/inst/dream.sh dream200 200 A
~/hone22/inst/dream.sh dream 2800 A
source /data/IsaacLab-Arena/yam.env
inspect-robots video ~/hone22/dream/*.json --out ~/hone22/dream/video > ~/hone22/dream_video.log 2>&1
for spec in "c_still A still 300" "c_two A two 1900" "c_heavy A heavy 1500" "c_steep A steep 1500" "c_inhand A inhand 2400" "c_middle A middle 1500" "c_guard A guard 1300" "c_oneface A oneface 1800"; do
  set -- $spec
  ~/hone22/inst/run.sh $1 $2 $3 --max-steps $4 --no-record
done
echo all > ~/hone22/batch2_done
