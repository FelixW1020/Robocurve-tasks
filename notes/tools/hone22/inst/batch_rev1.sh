#!/bin/bash
# batch_rev1.sh <names...>: run the named evidence runs one after another (rev1/<name>)
R=~/hone22/inst/run.sh
for n in "$@"; do
  case $n in
    A) bash $R rev1/A A full ;;
    B) bash $R rev1/B B full ;;
    still) bash $R rev1/c_still A still --no-record --max-steps 300 ;;
    two|heavy|steep|guard|middle|hover|reverse) bash $R rev1/c_$n A $n --no-record ;;
    setup) bash $R rev1/setup A still --cam 640x352 --max-steps 5 ;;
    dream200) bash ~/hone22/inst/dream.sh rev1/dream200 200 ;;
    dream) bash ~/hone22/inst/dream.sh rev1/dream 2800 ;;
  esac
  echo "$n $(date -u +%T)" >> ~/hone22/rev1/batch.log
done
echo done > ~/hone22/rev1/batch_done_$1
