#!/bin/bash
# peek.sh <run> [from step]: progress lines of a run on the instance
R=$HOME/benchmark-tasks/notes/tools/remote.sh
$R run "date -u; cat ~/helm21/$1/done 2>/dev/null; grep '^step' ~/helm21/$1/log.txt | python3 -c \"
import sys,re
lo=int('${2:-0}')
for l in sys.stdin:
    m=re.match(r'step (\d+) score (\S+) (\{.*?\]\]\}) \{', l)
    if not m: continue
    d=eval(m.group(3)); s=int(m.group(1))
    if (s%80==0 and s<lo) or (s%40==0 and s>=lo): print(s, d['score'], 'rim',d['rim_mm'],'tilt',d['tilt_deg'],'yaw',d['yaw_deg'],'lat',d['latched'],'chin',d['under_chin'],'depth',d['depth_mm'],'side',d['side_mm'],'lean',d['lean_deg'],'peak',d['peak_mm'],'bk',d['buckle_from_chin_mm'],'tw',d['twist_deg'],'rel',d['released'],d['still'], d['broken'] or '')
\"" | cut -c1-240
