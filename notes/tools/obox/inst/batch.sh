#!/bin/bash
# batch.sh: the evidence set on the final files, three runs at a time. Writes batch_done when all are finished.
cd ~/obox
rm -f batch_done
run() { rm -rf $1; bash inst/run.sh "$@"; }
( run A full --cam 640x352 --max-steps 6000; run controls/still still --cam 320x176 --max-steps 330; run controls/box box --cam 320x176 --max-steps 1200; run controls/inside inside --cam 320x176 --max-steps 1200 ) &
( run controls/letgo letgo --cam 320x176 --max-steps 6000; run controls/top top --cam 320x176 --max-steps 6000 ) &
( run controls/nodown nodown --cam 320x176 --max-steps 6000; run controls/pullout pullout --cam 320x176 --max-steps 6000 ) &
wait
md5sum task/*.py > batch_md5.txt
date -u +%H:%M:%S > batch_done
