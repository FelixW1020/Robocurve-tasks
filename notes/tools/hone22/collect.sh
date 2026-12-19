#!/bin/bash
# collect.sh <A run> <B run>: copy run records from the instance into notes/submission/<slug>/ and build the videos
R=~/benchmark-tasks/notes/tools/remote.sh
S=~/benchmark-tasks/notes/submission/hone-a-chefs-knife-on-a-steel
mkdir -p $S/A $S/B $S/controls $S/dream $S/earlier
$R get "~/hone22/$1/" $S/A/
$R get "~/hone22/$2/" $S/B/
for c in still two heavy steep inhand middle guard oneface; do
  $R run "test -f ~/hone22/c_$c/result.json" 2>/dev/null && mkdir -p $S/controls/$c && $R get "~/hone22/c_$c/" $S/controls/$c/
done
$R run 'ls ~/hone22/dream/*.json' >/dev/null 2>&1 && $R get '~/hone22/dream/' $S/dream/ && $R get '~/hone22/dream.log' $S/dream/dream.log
cd $S/A && ffmpeg -loglevel error -y -i demo_top_cam.mp4 -i demo_right_cam.mp4 -filter_complex hstack -c:v libx264 -pix_fmt yuv420p -movflags +faststart demo_top_and_right.mp4 && ls -la demo_top_and_right.mp4
ls $S $S/controls $S/dream | head -40
