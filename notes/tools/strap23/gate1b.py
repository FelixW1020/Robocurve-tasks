"""Reach for a near-level forward-pointing hand with fingers one above the other (closing vertical), both arms."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
ZT = 0.019 + 0.0762
def cell(arm, p, app, n):
    out = None
    for sgn in (1, -1):
        r = F.reach(arm, np.asarray(p, float), F.frame(app, sgn * np.asarray(n, float)))
        good = r[0] < 1.0 and r[1] < 1.0
        if out is None or (good, r[2]) > (out[0], out[1][2]): out = (good, r, sgn)
    g, r, s = out
    return f"{r[2]:4.2f}{'+' if s > 0 else '-'}" if g else " --  "
XS = (0.16, 0.20, 0.24, 0.28, 0.32, 0.36, 0.40)
for arm in ("left", "right"):
    for th in (8, 15, 25):
        t = math.radians(th); app = np.array((math.cos(t), 0, -math.sin(t))); up = np.array((math.sin(t), 0, math.cos(t)))
        for zp in (ZT + 0.035, ZT + 0.05):
            print(f"{arm} th {th} pinch z {zp:.3f}; cols pinch x {XS}")
            for y in (-0.14, -0.09, -0.04, 0.0, 0.04, 0.09, 0.14):
                print(f"   y {y:+.2f}  " + " ".join(cell(arm, (x, y, zp), app, up) for x in XS))
