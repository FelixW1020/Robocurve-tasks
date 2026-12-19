import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as G
W, L = 0.0635, 0.0889
def sol(arm, p, app, n):
    best = None
    for sgn in (1, -1):
        r = F.reach(arm, np.asarray(p, float), F.frame(app, sgn * n))
        if r[0] < 1 and r[1] < 1 and (best is None or r[2] > best[2]): best = r
    return best
zm, x0 = 0.030, 0.26
for ap, aq in ((18, 22), (23, 27), (28, 32), (33, 37)):
    AP, AQ = math.radians(ap), math.radians(aq)
    appL, nL = (0, -math.sin(AP), -math.cos(AP)), np.array([0, math.cos(AP), -math.sin(AP)])
    appR, nR = (0, math.sin(AQ), -math.cos(AQ)), np.array([0, math.cos(AQ), math.sin(AQ)])
    for s in (0.030, 0.040):
        topP, topQ = zm + L * math.cos(AP), zm + L * math.cos(AQ)
        c = L * math.sin(AQ) + 0.003            # ridge half-spacing so that inner feet clear
        xl, xr = x0 + W + s - 0.004, x0 + 0.004
        line = f"lean {ap}/{aq} s {s} c {c*1000:.0f}:"
        for name, yr in (("f1", c), ("f2", -c)):
            l = sol("left", (xl, yr, topP + 0.002), appL, nL); r = sol("right", (xr, yr - 0.002, topQ + 0.002), appR, nR)
            if l is None or r is None: line += f" {name} unreachable"; continue
            cl = G.closest(G.arm_points("left", l[3], 0.1), G.arm_points("right", r[3], 0.1))
            line += f" {name} rooms {l[2]:.2f}/{r[2]:.2f} gap {cl[0] * 1000:.0f}mm {cl[1]}-{cl[2]};"
        print(line)
