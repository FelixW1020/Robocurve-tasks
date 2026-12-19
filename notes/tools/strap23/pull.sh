#!/bin/bash
# copy run records (and videos if made) from the instance: pull.sh name ...
EV=~/benchmark-tasks/notes/submission/cut-the-strapping-off-a-delivered-carton
mkdir -p $EV
for n in "$@"; do
  mkdir -p $EV/$n
  rsync -a --exclude '*.json.frames' --include 'result.json' --include 'adhoc_*.json' --include 'video/***' --include 'video.log' --exclude '*' yam-eval-launchable-5a3064:~/strap23/runs/$n/ $EV/$n/ 2>/dev/null
  ssh yam-eval-launchable-5a3064 "grep -E 'strap . cut|== (start|end)' ~/strap23/runs/$n.log" 2>/dev/null | grep -v Pseudo > $EV/$n/log_cuts.txt
  ssh yam-eval-launchable-5a3064 "grep '\[strapkit\] t=' ~/strap23/runs/$n.log | tail -1" 2>/dev/null | grep -v Pseudo > $EV/$n/last_trace.txt
  python3 - "$EV/$n" <<'PY'
import re,sys,pathlib
d=pathlib.Path(sys.argv[1]); t=(d/'log_cuts.txt').read_text()
out=[]
for m in re.finditer(r"strap (\d) cut .*?the (\w+)_robot gripper pressed on it with at least ([\d.]+) N, ([\d.]+) cm from the cut",t):
    which = 'near' if m.group(1)=='0' else 'far'
    out.append(f"other gripper on the {which} strap with at least {m.group(3)} N, {m.group(4)} cm from the cut" if float(m.group(3)) >= 0.005 else f"other gripper not touching the {which} strap")
(d/'cuts.txt').write_text("; ".join(out)+"\n" if out else "")
PY
  echo "$n: $(python3 -c "import json;d=json.load(open('$EV/$n/result.json'));print(d.get('task_score'),d.get('total_steps'))" 2>/dev/null) $(ls $EV/$n | tr '\n' ' ')"
done
