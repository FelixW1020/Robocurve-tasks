import json, sys
out, every = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10**9)
r = json.load(open(f"/home/ubuntu/tube/{out}/result.json"))
print({k: r[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps", "worst_ik")})
print("step score | lid up off tilt gap flags(vial secured in_tube taken released still) | carrier mm | lid mm | vial mm | L err | R err | L gap R gap")
for t in r["trace"]:
    if t["step"] % every or not lo <= t["step"] <= hi:
        continue
    k, h, p = t["task"], t["hands"], t["places"]
    err = lambda a: [round(x - y, 0) for x, y in zip(a["tool_mm"], a["want_mm"])]
    fl = "".join("1" if k[m] else "0" for m in ("vial_in", "secured", "in_tube", "taken", "released", "still"))
    print(f"{t['step']:4d} {t['score']:.2f} | {k['lid_deg']:5.1f} {k['top_up_mm']:6.1f} {k['off_axis_mm']:5.1f} {k['tilt_deg']:4.1f} {k['gripper_gap_mm']:5.1f} {fl} | "
          f"{[round(v) for v in p['carrier']]} | {[round(v) for v in p['lid']]} | {[round(v) for v in p['vial']]} | {err(h['left'])} | {err(h['right'])} | {h['left']['gap_mm']} {h['right']['gap_mm']} | droop {h['left'].get('droop_deg')} {h['right'].get('droop_deg')}"
          + (f" BROKEN {k['broken']}" if k["broken"] else ""))
print("end:", json.dumps(r["end"]["task"]))
