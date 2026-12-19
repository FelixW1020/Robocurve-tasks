import json, sys
out, every = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10**9)
r = json.load(open(f"/home/ubuntu/shade/{out}/result.json")) if not out.startswith("/") else json.load(open(out))
print({k: r[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps", "worst_ik")})
print("start:", r["start"]["task"], r["start"]["places"])
print("step score  up_mm off_mm tilt  lamp(lean,moved) loops  flags(fell over on seat lampok rel still) nearS nearL | L err gap | R err gap tool | shade xyz | lamp xyz")
for t in r["trace"]:
    if t["step"] % every or not lo <= t["step"] <= hi:
        continue
    k, h = t["task"], t["hands"]
    err = lambda a: [round(x - y, 0) for x, y in zip(a["tool_mm"], a["want_mm"])]
    fl = "".join("1" if k[n] else "0" for n in ("fell", "over", "on", "seated", "lamp_ok", "released", "still"))
    print(f"{t['step']:4d} {t['score']:.2f} {k['up_mm']:7.1f} {k['off_mm']:6.1f} {k['tilt_deg']:5.1f} ({k['lamp_lean_deg']:4.1f},{k['lamp_moved_mm']:5.1f}) {k['loops_deg']} {fl} {k['near_shade_mm']:5.0f} {k['near_lamp_mm']:5.0f} | {err(h['left'])} {h['left']['gap_mm']:.0f} | {err(h['right'])} {h['right']['gap_mm']:.1f} {h['right']['tool_mm']} | {t['places']['lamp_shade']} | {t['places']['accent_lamp']}")
print("end:", r["end"]["task"], r["end"]["places"])
