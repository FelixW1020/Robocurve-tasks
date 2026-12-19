#!/usr/bin/env python3
"""case23-sum.py <out> [every] [lo hi]: one line per traced step of ~/case23/<out>/result.json."""
import json, sys
o = sys.argv[1]; every = int(sys.argv[2]) if len(sys.argv) > 2 else 40
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10 ** 9)
d = json.load(open(f"/home/ubuntu/case23/{o}/result.json")) if False else json.load(open(__import__("os").path.expanduser(f"~/case23/{o}/result.json")))
print("score", d["task_score"], "success", d["success"], "steps", d["steps"], "script", d["script_steps"], "ik", d["worst_ik"])
for t in d["trace"]:
    if t["step"] % every or not lo <= t["step"] <= hi:
        continue
    k, c, h = t["task"], t["cards"], t["hands"]
    f = k['folds']; r = lambda v: [round(x) if abs(x) > 99 else x for x in v]
    print(f"{t['step']:4d} {t['phase'][:12]:<12} s{k['score']} in{k['inside']} w{k['width_mm']:.1f} l{k['length_mm']:.1f} f{f.get('flap')}/{f.get('tongue')}/{f.get('dust_l')}/{f.get('dust_r')} tip{k['tip_mm']} box{k['box_mm']} y{k['box_yaw']} t{k['box_tilt']} |c x{r(c['x_mm'])} y{r(c['y_mm'])} z{r(c['z_mm'])} yaw{c['yaw']} |L{h['left']['tool_mm']} g{h['left']['gap_mm']} |R{h['right']['tool_mm']} w{h['right']['want_mm']} g{h['right']['gap_mm']}")
e = d["end"]["task"]; print("end", {k: e[k] for k in ("score", "inside", "flat", "width_mm", "length_mm", "folds", "tip_mm", "shut", "tucked", "dust", "box_tilt", "box_mm", "box_yaw", "rest", "near_mm", "out")})
