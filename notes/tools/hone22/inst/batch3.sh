#!/bin/bash
# after the first batch on the final scorer: layout B, then the remaining controls
until [ -f ~/hone22/batch_done ]; do sleep 5; done
for spec in "b3 B full 2800 -" "c_still A still 300 --no-record" "c_guard A guard 1300 --no-record" "c_middle A middle 1500 --no-record" "c_two A two 1900 --no-record" "c_oneface A oneface 1800 --no-record" "c_inhand A inhand 2400 --no-record"; do
  set -- $spec
  [ "$(date -u +%H%M)" -ge 0215 ] && break
  if [ "$5" = "-" ]; then ~/hone22/inst/run.sh $1 $2 $3 --max-steps $4; else ~/hone22/inst/run.sh $1 $2 $3 --max-steps $4 $5; fi
done
echo all > ~/hone22/batch3_done
