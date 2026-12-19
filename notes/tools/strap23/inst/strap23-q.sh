#!/bin/bash
# the evidence set, two simulations at a time
cd ~/strap23
pair() { ( ./strap23-run.sh $1 > /dev/null 2>&1 & ); ( ./strap23-run.sh $2 > /dev/null 2>&1 & ); sleep 8; n1=$(echo $1 | cut -d" " -f1); n2=$(echo $2 | cut -d" " -f1); until [ -f runs/$n1.done ] && [ -f runs/$n2.done ]; do sleep 5; done; }
pair "fA 1500 yam_scripted STRAP_DEBUG=1" "fB 1500 yam_scripted STRAP_DEBUG=1 STRAP_LOT=B"
pair "c_nohold 660 yam_scripted STRAP_DEBUG=1 DEMO_NO_HOLD=1" "c_one 420 yam_scripted STRAP_DEBUG=1 DEMO_STRAPS=1"
pair "c_keep 660 yam_scripted STRAP_DEBUG=1 DEMO_KEEP=1" "c_dig 420 yam_scripted STRAP_DEBUG=1 DEMO_STRAPS=1 DEMO_SOLE_MM=80"
pair "c_lift 260 yam_scripted STRAP_DEBUG=1 DEMO_STRAPS=0" "c_still 100 yam_scripted STRAP_DEBUG=1 DEMO_STILL=1"
pair "setup 5 yam_scripted DEMO_STILL=1 CAM_W=640 CAM_H=352" "dream200 200 dream"
touch runs/q.done
