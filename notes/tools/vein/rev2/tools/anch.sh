#!/bin/bash
# anch.sh <out> <lo> <hi> [every]: the anchoring hand and the skin patch between two steps
~/benchmark-tasks/notes/tools/remote.sh run "source /data/IsaacLab-Arena/yam.env >/dev/null 2>&1; python - <<'P'
import json
r=json.load(open('/home/ubuntu/vein2/$1/result.json'))
for t in r['trace']:
    if $2<=t['step']<=$3 and t['step']%${4:-5}==0:
        h=t['hands']['right']; k=t['task']
        print(t['step'], 'score', t['score'], 'trac', k['traction_mm'], 'R tool', h['tool_mm'], 'want', h['want_mm'], 'patch', t['places'].get('skin_patch'))
P" 2>&1 | tail -40
