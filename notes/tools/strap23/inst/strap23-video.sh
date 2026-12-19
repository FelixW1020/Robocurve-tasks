#!/bin/bash
# usage: strap23-video.sh name ...   writes runs/<name>/video/*.mp4 from the stored frames
source /data/IsaacLab-Arena/yam.env
for name in "$@"; do
  d=~/strap23/runs/$name
  inspect-robots video $d/adhoc_*.json --out $d/video > $d/video.log 2>&1
  ls $d/video 2>/dev/null | tr '\n' ' '; echo " <- $name"
done
