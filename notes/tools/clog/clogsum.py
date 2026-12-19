import json, sys
out, every = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10**9)
r = json.load(open(f"/home/ubuntu/clog/{out}/result.json")) if not out.startswith("/") else json.load(open(out))
print({k: r[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps", "worst_ik")})
print("step score knee  toe(x,y,z)mm        cross(x,y)   ankle lean  low  flags(toes thr off rel still) | L err mm gap | R err mm gap | clog xyz")
for t in r["trace"]:
    if t["step"] % every or not lo <= t["step"] <= hi:
        continue
    k, h = t["task"], t["hands"]
    err = lambda a: [round(x - y, 0) for x, y in zip(a["tool_mm"], a["want_mm"])]
    fl = "".join("1" if k[n] else "0" for n in ("toes_under", "through_ring", "off_floor", "released", "still"))
    print(f"{t['step']:4d} {t['score']:.2f} {k['knee_deg']:5.1f} {str(k['toe_mm']):22s} {str(k['cross_mm']):16s} {k['ankle_up_mm']:5.0f} {k['lean_deg']:4.0f} {k['clog_low_mm']:5.0f} {fl} | {err(h['left'])} {h['left']['gap_mm']:.0f} | {err(h['right'])} {h['right']['gap_mm']:.0f} | {t['places']['clog']} leg {t['places']['leg']}")
print("end:", r["end"]["task"])
