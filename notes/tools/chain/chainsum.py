"""chainsum.py <run dir> [from] [to] [every]: one short line per traced step of a demo run (lengths in mm).
plate = the stud against the door plate (u along the slot from the keyhole, v up, w off the face); hold = against the
holder's hole (along the wall, up, off the face); flags t = in the track, p = parked."""
import json, sys
d = json.load(open(sys.argv[1].rstrip("/") + "/result.json"))
a = int(sys.argv[2]) if len(sys.argv) > 2 else 0
b = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 9
ev = int(sys.argv[4]) if len(sys.argv) > 4 else 10
print({k: d[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps")}, d["worst_ik"]["right"], d["worst_ik"]["left"])
k = d["start"]["task"]; print("start stud", d["start"]["stud"])
f = lambda v: "[" + " ".join(f"{x:.1f}" for x in v) + "]"
for t in d["trace"]:
    if a <= t["step"] <= b and t["step"] % ev == 0:
        k, h = t["task"], t["hands"]
        print(f"{t['step']:4d} {t['phase'][:8]:8s} {t['score']:.2f} door {k['door_deg']:5.1f} plate {f(k['plate_mm'])} tilt {k['tilt_deg']:4.1f} hold {f(k['holder_mm'])} "
              f"{'t' if k['in_track'] else '-'}{'p' if k['parked'] else '-'} rch {k['reach_mm']:.0f} | L {f(h['left']['tool_mm'])} g {h['left']['gap_mm']} o {h['left']['off_deg']}")
k = d["end"]["task"]; print("end", {x: k[x] for x in ("score", "on", "opened", "off", "end_ok", "at", "door_deg", "plate_mm", "holder_mm", "in_track", "parked", "near_mm")})
