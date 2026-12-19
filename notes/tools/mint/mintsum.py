"""mintsum.py <run dir>...: one line per run from result.json, plus when each mint left the box and the lid's angle by phase."""
import json, sys
for d in sys.argv[1:]:
    try:
        r = json.load(open(f"{d}/result.json"))
    except Exception as e:
        print(d, "no result:", e); continue
    e = r["end"]["task"]
    print(f"{d.split('/')[-1]:14s} lot {r['lot']} mode {r['mode']:5s} score {r['task_score']} steps {r['steps']} (script {r['script_steps']}) dish {e['in_dish']} box {e['in_box']} spilled {e['spilled']} lid {e['lid_deg']} shut {e['shut']} down {e['down']} near {e['near_mm']} low {e['low_mm']} left_at {e['left_at']} pour {r.get('pour')}")
    seen = {}
    for t in r["trace"]:
        seen.setdefault(t["phase"], []).append(t)
    for ph, ts in seen.items():
        lids = [t["task"]["lid_deg"] for t in ts]
        tilts = [t["box"][3] for t in ts]
        print(f"     {ph:6s} steps {ts[0]['step']}-{ts[-1]['step']} lid {min(lids)}..{max(lids)} end {lids[-1]}  box tilt {min(tilts)}..{max(tilts)}  box end {ts[-1]['box']}  dish {ts[-1]['task']['in_dish']} spilled {ts[-1]['task']['spilled']}")
