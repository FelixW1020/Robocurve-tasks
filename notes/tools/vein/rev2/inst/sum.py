import json, sys
out, every = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10**9)
r = json.load(open(f"/home/ubuntu/vein2/{out}/result.json"))
print({k: r[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps", "worst_ik")})
print("step score | state depth angle bevel tip_mm | holder drawn reach held kept vein still | trac_mm resistN | L err mm gap | R err mm")
for t in r["trace"]:
    if t["step"] % every or not lo <= t["step"] <= hi:
        continue
    k, h = t["task"], t["hands"]
    err = lambda a: [round(x - y, 1) for x, y in zip(a["tool_mm"], a["want_mm"])]
    fl = "".join("1" if k[m] else "0" for m in ("drawn", "reached", "held", "kept", "in_vein", "still"))
    print(f"{t['step']:4d} {t['score']:.2f} | {k['state']:3s} {k['depth_mm']:6.2f} {k['angle']:5.1f} {k['bevel']:5.1f} {k['tip_mm']} | {str(k['holder']):5s} {fl} | {k['traction_mm']:5.1f} {k['resist_N']:4.2f} | {err(h['left'])} {h['left']['gap_mm']} | {err(h['right'])}" + (f" VOID {k['void']}" if k["void"] else ""))
print("felt:", r.get("felt")); print("end:", json.dumps(r["end"]["task"]))
