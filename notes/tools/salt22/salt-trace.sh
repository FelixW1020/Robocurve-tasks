#!/bin/bash
# salt-trace.sh <out> [from step]: when grains left the scoop, from a run's result.json
python3 - "$1" "${2:-130}" <<PY
import json,sys
r=json.load(open("/home/ubuntu/salt22/%s/result.json"%sys.argv[1]))
prev=None
for t in r["trace"]:
    if t["step"]<int(sys.argv[2]): continue
    k=t["task"]; n=k["in_scoop"]
    if n!=prev or t["step"]%40==0:
        print(t["step"], t["phase"][:20], "pitch,yaw", k["scoop_mm_pitch_yaw"][3:], "in", n, k["cells"], "turf", k["turf"], "stray", k["stray"], "off", t["hands"]["left"]["off_deg"])
    prev=n
print("score", r["task_score"], "steps", r["steps"])
PY
