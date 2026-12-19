import json, sys
out, every = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10**9)
r = json.load(open(f"/home/ubuntu/door22/{out}/result.json"))
print({k: r[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps", "worst_ik")})
print("step score | theta lift flip gap_mm rise_mm grip_gap flags(cam seated down released still) | L err mm | R err mm | L gap R gap | droop L R")
for t in r["trace"]:
    if t["step"] % every or not lo <= t["step"] <= hi:
        continue
    k, h = t["task"], t["hands"]
    err = lambda a: [round(x - y, 0) for x, y in zip(a["tool_mm"], a["want_mm"])]
    fl = "".join("1" if k[m] else "0" for m in ("cam", "seated", "keeper_down", "released", "still"))
    print(f"{t['step']:4d} {t['score']:.2f} | {k['theta_deg']:6.2f} {k['lift_deg']:5.2f} {k['flip_deg']:6.1f} {k['seat_gap_mm']:6.1f} {k['seat_rise_mm']:5.1f} {k['gripper_gap_mm']:6.1f} {fl} | "
          f"{err(h['left'])} | {err(h['right'])} | {h['left']['gap_mm']} {h['right']['gap_mm']} | {h['left'].get('droop_deg')} {h['right'].get('droop_deg')}")
print("end:", json.dumps(r["end"]["task"]))
