#!/usr/bin/env python3
"""case23-log.py <out> [lo hi]: compact lines from a running demo's log (one per 20 steps)."""
import ast, os, re, sys
o = sys.argv[1]; lo, hi = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 10 ** 9)
for l in open(os.path.expanduser(f"~/case23/{o}/log.txt")):
    m = re.match(r"step (\d+) (.*?) score (\S+) (\{.*\}) cards (\{.*\}) L (\{.*\}) R (\{.*\})$", l.strip())
    if not m or not lo <= int(m.group(1)) <= hi:
        continue
    k, c, L, R = (ast.literal_eval(m.group(i)) for i in (4, 5, 6, 7))
    f = k.get("folds", {})
    print(m.group(1), m.group(2)[:10], f"s{k['score']} in{k['inside']} w{k['width_mm']:.1f} l{k['length_mm']:.1f} f{f.get('flap')}/{f.get('tongue')}/{f.get('dust_l')}/{f.get('dust_r')} tip{k.get('tip_mm')} box{k['box_mm']} y{k['box_yaw']} t{k['box_tilt']}",
          f"|c x{[round(v) for v in c['x_mm']]} y{c['y_mm']} z{c['z_mm']} yaw{c['yaw']} |L{[round(v) for v in L['tool_mm']]} |R{R['tool_mm']} g{R['gap_mm']}")
