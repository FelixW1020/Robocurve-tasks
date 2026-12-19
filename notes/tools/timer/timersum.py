import json, sys
out, every = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10**9)
r = json.load(open(f"/home/ubuntu/timer/{out}/result.json")) if not out.startswith("/") else json.load(open(out))
print({k: r[k] for k in ("lot", "mode", "task_score", "success", "steps", "script_steps", "worst_ik")})
print("start:", r["start"]["task"], r["start"]["places"])
print("step score  min   max wound flags(stand rel still) tilt up near | L err gap roll(cmd) | R err gap roll(cmd) | timer xyz | top xyz")
for t in r["trace"]:
    if t["step"] % every or not lo <= t["step"] <= hi:
        continue
    k = t["task"]
    fl = "".join("1" if k[n] else "0" for n in ("standing", "released", "still"))
    hs = []
    for n in ("left", "right"):
        h = t["hands"][n]
        err = [round(x - y, 0) for x, y in zip(h["tool_mm"], h["want_mm"])]
        hs.append(f"{err} {h['gap_mm']:.1f} {h['roll_deg']:.0f}({h['roll_cmd_deg']:.0f})")
    print(f"{t['step']:4d} {t['score']:.2f} {k['minutes']:6.2f} {k['max_minutes']:5.1f} {int(k['wound'])} {fl} {k['tilt_deg']:5.1f} {k['up_mm']:6.1f} {k['near_mm']:6.1f} | {hs[0]} | {hs[1]} | {t['places']['timer']} | {t['places']['timer_top']}")
print("end:", r["end"]["task"])
