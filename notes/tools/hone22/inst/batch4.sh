#!/bin/bash
# after everything else: a larger setup picture from a five-step run with the arms still
until [ -f ~/hone22/batch3_done ]; do sleep 5; done
~/hone22/inst/run.sh setup640 A still --max-steps 5 --cam 640x352
echo all > ~/hone22/batch4_done
