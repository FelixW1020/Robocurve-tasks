import json, sys
out, every = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10**9)
r = json.load(open(f"/home/ubuntu/hone22/{out}/result.json"))
print({k: r[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps", "worst_ik")})
print("step score cnt g | gap s t ang face | lean tip | knife_in_hand | steel_in_hand | L err R err | gaps")
for t in r["trace"]:
    if t["step"] % every or not lo <= t["step"] <= hi:
        continue
    k, h, p = t["task"], t["hands"], t["places"]
    err = lambda a: [round(x - y, 1) for x, y in zip(a["tool_mm"], a["want_mm"])]
    print(f"{t['step']:4d} {t['score']:.2f} {k['counted_strokes']} {k['scale_g']:7.1f} | {p['gap_mm']} {p['s_mm']} {p['t_mm']} {p['angle']} {p['face']} | "
          f"{p['steel_lean_deg']} {p['steel_tip']} | {p['knife_in_hand']} | {p['steel_in_hand']} | {err(h['left'])} {err(h['right'])} | {h['left']['gap_mm']} {h['right']['gap_mm']}"
          + (f" VOID {k['void']}" if k["void"] else ""))
e = r["end"]["task"]
for s in e.pop("strokes"):
    print("  stroke", s)
print("end:", json.dumps(e))
