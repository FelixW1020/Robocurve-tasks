#!/bin/bash
# batch.sh "<out lot mode steps>" ...: run the listed demo runs one after another
for spec in "$@"; do
  set -- $spec
  ~/hone22/inst/run.sh $1 $2 $3 --max-steps $4 ${5:+$5}
done
echo all > ~/hone22/batch_done
