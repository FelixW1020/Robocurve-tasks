import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
def cell(arm, p, app, n):
    out = None
    for sgn in (1, -1):
        r = F.reach(arm, np.asarray(p, float), F.frame(app, sgn * np.asarray(n, float)))
        good = r[0] < 1.0 and r[1] < 1.0
        if out is None or (good, r[2]) > (out[0], out[1][2]): out = (good, r, sgn)
    g, r, s = out
    return f"{r[2]:4.2f}{'+' if s > 0 else '-'}" if g else " --  "
XS = (0.26, 0.30, 0.34, 0.38, 0.42, 0.46, 0.50, 0.54)
print("RIGHT hand leaning forward by g (wrist toward the robot), closing along y; cols TCP x", XS)
for g in (0, 15, 30, 45):
    a = math.radians(g); app = (math.sin(a), 0, -math.cos(a))
    for z in (0.141, 0.19):
        for y in (-0.08, -0.02, 0.03):
            print(f"  g {g:2d} z {z:.3f} y {y:+.2f}  " + " ".join(cell("right", (x, y, z), app, (0, 1, 0)) for x in XS))
