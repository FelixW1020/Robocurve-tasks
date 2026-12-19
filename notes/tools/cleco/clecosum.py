"""clecosum.py <run dir> [fastener index] [every]: one line per traced step of a run's result.json."""
import json, sys
d = json.load(open(sys.argv[1].rstrip("/") + "/result.json"))
k = int(sys.argv[2]) if len(sys.argv) > 2 else 0
every = int(sys.argv[3]) if len(sys.argv) > 3 else 1
print({x: d[x] for x in ("lot", "mode", "task_score", "success", "steps")})
for n, t in enumerate(d["trace"]):
    if n % every:
        continue
    r = t["task"]; f = r["fits"][k]
    print(f"{t['step']:4d} {t['phase']:8s} sc {r['score']:.2f} nose {f.get('nose')} press {f.get('pressed_mm')} closed {f.get('closed_deg')} off {f.get('off_mm')} "
          f"noseup {f.get('nose_mm')} tilt {f.get('tilt_deg')} below {f.get('below_mm')} out {f.get('outside_mm')} gap {f.get('gap_mm')} lap {f.get('lap_mm')} "
          f"| sq {r['squeeze_deg']} pl {r['pliers_mm']} up {r.get('upper_mm_tilt')} cl {r['clamped']} | R {t['hands'].get('right', {}).get('tool_mm')} gap {t['hands'].get('right', {}).get('gap_mm')}")
