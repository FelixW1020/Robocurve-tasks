"""clampsum.py <result.json> [every]: one line per sampled step of a clamp demo's trace."""
import json, sys
r = json.load(open(sys.argv[1])); every = int(sys.argv[2]) if len(sys.argv) > 2 else 100
print("frames apart at the start (deg):", r["start"].get("frames_apart_deg"))
print("lot", r["lot"], "mode", r["mode"], "score", r["task_score"], "steps", r["steps"], "script", r["script_steps"], "failed", r.get("failed"), "ik", r["worst_ik"])
last = None
for t in r["trace"]:
    k = t["task"]; flags = "".join(c if k[n] else "-" for c, n in (("M", "made"), ("R", "round"), ("C", "caught"), ("T", "tight")))
    change = flags != last
    if t["step"] % every == 0 or change:
        f, h = k["fit"], t["hands"]
        err = lambda s: [round(a - b, 1) for a, b in zip(h[s]["tool_mm"], h[s]["want_mm"])]
        print(f'{t["step"]:5d} {t["score"]} {flags} gask off {f["gasket_off"]:6.1f} gap {f["gasket_gap"]:6.1f} tilt {f["gasket_tilt"]:4.1f} | elb off {f["elbow_off"]:6.1f} gap {f["elbow_gap"]:6.1f} tilt {f["elbow_tilt"]:4.1f} | '
              f'held off {k["held"]["off"]:6.1f} up {k["held"]["up"]:6.1f} tilt {k["held"]["tilt"]:4.1f} | swing off {k["swing"]["off"]:6.1f} up {k["swing"]["up"]:5.1f} | open {k["open_deg"]:6.1f} bolt {k["bolt_out_deg"]:6.1f} seat {k["seat_mm"]:6.1f} nut {k["nut_mm"]:5.2f} '
              f'turns {k["thread"]["turns"]:5.2f} past {k["thread"]["past"]:5.2f} | near {k["near_mm"]:5.1f} | L err {err("left")} gap {h["left"]["gap_mm"]:4.1f} off {h["left"].get("off_deg", 0):4.1f} R err {err("right")} gap {h["right"]["gap_mm"]:4.1f} off {h["right"].get("off_deg", 0):4.1f}')
    last = flags
e = r["end"]["task"]; print("end:", {k: e[k] for k in ("score", "made", "round", "caught", "tight", "released", "still", "first")})
