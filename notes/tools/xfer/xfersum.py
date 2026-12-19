import json, sys
out, every = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10**9)
r = json.load(open(f"/home/ubuntu/xfer/{out}/result.json")) if not out.startswith("/") else json.load(open(out))
print({k: r[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps", "worst_ik")})
print("start", r["start"]["places"])
print("step score dirty(fo fi pa ca cb) on down rdy up gap over | R err mm padgap lean | tail | tipA | cup_a | cup_b | tilt")
for t in r["trace"]:
    if t["step"] % every or not lo <= t["step"] <= hi:
        continue
    k, h, p = t["task"], t["hands"]["right"], t["places"]
    err = [round(x - y, 0) for x, y in zip(h["tool_mm"], h["want_mm"])]
    d = "".join("1" if k["dirty"][n] else "0" for n in ("forceps", "field", "pack", "cup_a", "cup_b"))
    print(f"{t['step']:4d} {t['score']:.2f} {d} {k['cups_on']} {int(k['forceps_down'])} {int(k['forceps_ready'])} {k['tips_up_mm']:6.1f} {k['tip_gap_mm']:5.1f} {int(k['arm_over'])} | {err} {h['gap_mm']:.1f} {h['lean_deg']:.0f} | {p['forceps']} | {p['tip_a']} | {p['cup_a']} | {p['cup_b']} | {p['tilt_deg']}")
print("end:", r["end"]["task"])
