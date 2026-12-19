#!/bin/bash
# the revision's evidence set at one seal value: A, B, six controls, then Dream-1 (200-step test, then the full run)
cd ~/door22
S=${1:-20}
./run2.sh A A full $S
if ! grep -q '"success": true' ~/door22/rev1/A/result.json; then touch ~/door22/rev1/q2.failed; exit 1; fi
./run2.sh B B full $S
./run2.sh c_cam A cam $S
./run2.sh c_nolift A nolift $S
./run2.sh c_seat A seat $S
./run2.sh c_held A held $S
./run2.sh c_false A false $S
./run2.sh c_still A still $S --no-record
touch ~/door22/rev1/q2.controls.done
./dream2.sh dream200 200 A
if grep -q "exit 0" ~/door22/rev1/dream200.log; then
  ./dream2.sh dream 900 A
  source /data/IsaacLab-Arena/yam.env
  inspect-robots video ~/door22/rev1/dream/adhoc_*.json --out ~/door22/rev1/dream/video > ~/door22/rev1/dream_video.log 2>&1
fi
touch ~/door22/rev1/q2.done
