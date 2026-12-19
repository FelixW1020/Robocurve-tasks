import json, sys
out, every = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10**9)
r = json.load(open(f"/home/ubuntu/foot/{out}/result.json"))
print({k: r[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps", "worst_ik")})
print("step score | side: knee plate gap low flags(down on rel still struck) fastest | L err mm | R err mm")
for t in r["trace"]:
    if t["step"] % every or not lo <= t["step"] <= hi:
        continue
    k, h = t["task"], t["hands"]
    err = lambda a: [round(x - y, 0) for x, y in zip(a["tool_mm"], a["want_mm"])]
    row = []
    for n in ("right", "left"):
        s = k[n]
        fl = "".join("1" if s[m] else "0" for m in ("down", "on", "released", "still", "struck"))
        row.append(f"{n[0]}: {s['knee_deg']:5.1f} {s['plate_deg']:5.1f} {s['gap_mm']:5.1f} {s['low_mm']:6.1f} {fl} {s['fastest_deg_s']:5.1f}")
    print(f"{t['step']:4d} {t['score']:.2f} | " + " | ".join(row) + f" | {err(h['left'])} | {err(h['right'])}" + (f" BROKEN {k['broken']}" if k["broken"] else ""))
print("end:", json.dumps(r["end"]["task"]))
