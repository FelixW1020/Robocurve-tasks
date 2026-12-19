#!/bin/bash
# salt-sum.sh <out>: one line per logged step of a run
grep -E "^step" ~/salt22/$1/log.txt | sed -E "s/.*step ([0-9]+) ([a-z A-Z0-9:.]+) score ([0-9.]+) .*cells.: (\[[^]]*\]).*turf.: ([0-9]+), .in_scoop.: ([0-9]+), .stray.: ([0-9]+).*scoop_mm_pitch_yaw.: (\[[^]]*\]).*/\1 \2 s=\3 cells=\4 turf=\5 in=\6 stray=\7 scoop=\8/"
echo "done: $(cat ~/salt22/$1/done 2>/dev/null)"; grep -E "Traceback|Error" ~/salt22/$1/log.txt | tail -3
