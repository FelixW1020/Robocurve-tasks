"""chainfeel.py <run dir> [from] [to] [every]: what the searches by feel found, and the trace through them (mm)."""
import json, sys
d = json.load(open(sys.argv[1].rstrip("/") + "/result.json"))
a = int(sys.argv[2]) if len(sys.argv) > 2 else 940
b = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 9
ev = int(sys.argv[4]) if len(sys.argv) > 4 else 10
e = d["end"]["task"]
print({k: d[k] for k in ("lot", "mode", "task_score", "success", "steps")}, e["at"], "door", e["door_deg"], "parked", e["parked"])
for f in d.get("felt", []):
    print("  felt", f)
for t in d["trace"]:
    if a <= t["step"] <= b and t["step"] % ev == 0:
        k, h = t["task"], t["hands"]["left"]
        print(f"{t['step']:5d} {t['phase'][:9]:9s} {t['score']:.2f} door {k['door_deg']:5.2f} plate {k['plate_mm']} tilt {k['tilt_deg']:4.1f} hold {k['holder_mm']} | tool {h['tool_mm']} cmd {h['want_mm']} g {h['gap_mm']}")
