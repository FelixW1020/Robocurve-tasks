import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as G
ZT = 0.019 + 0.0762
def best(arm, p, app, n):
    out = None
    for sgn in (1, -1):
        r = F.reach(arm, np.asarray(p, float), F.frame(app, sgn * np.asarray(n, float)))
        good = r[0] < 1.0 and r[1] < 1.0
        if out is None or (good, r[2]) > (out[0], out[1][2]): out = (good, r, sgn)
    return out
def cell(arm, p, app, n):
    g, r, s = best(arm, p, app, n); return (f"{r[2]:4.2f}{'+' if s > 0 else '-'}" if g else " --  "), (r[3] if g else None)
XS = (0.18, 0.22, 0.26, 0.30, 0.34, 0.38, 0.42)
print("RIGHT hand pointing left (+y), fingers one above the other; TCP z above table; cols TCP x", XS)
for ph in (0, 10, 20):
    p_ = math.radians(ph); app = np.array((0, math.cos(p_), -math.sin(p_))); up = np.array((0, math.sin(p_), math.cos(p_)))
    for z in (0.136, 0.17):
        for y in (-0.06, -0.03, 0.0, 0.03, 0.06):
            print(f" down {ph:2d} z {z:.3f} tcp y {y:+.2f}  " + " ".join(cell("right", (x, y, z), app, up)[0] for x in XS))
print("clearance at the cut: right TCP (xs-0.023-0.06, yc-0.007, ZT+0.041), left tips at (xs, yh)")
a = math.radians(35); appL = np.array((0, -math.sin(a), -math.cos(a)))
for xs in (0.325, 0.455):
    for yc, yh in ((0.03, 0.08), (0.05, 0.095), (0.0, 0.05)):
        cr, qr = cell("right", (xs - 0.083, yc - 0.007, ZT + 0.041), (0, 1, 0), (0, 0, 1))
        cl, ql = cell("left", np.array((xs, yh, ZT + 0.001)) - appL * 0.0127, appL, (1, 0, 0))
        cc = "-"
        if qr is not None and ql is not None:
            c = G.closest(G.arm_points("left", ql, 0.1), G.arm_points("right", qr, 0.1)); cc = f"{c[0]*1000:.0f} mm {c[1:]}"
        print(f"  xs {xs} yc {yc} yh {yh}: right {cr} left {cl} arm-arm {cc}")
print("pickup: right straight down closing y at z 0.0137 and lifted 0.10:")
for y in (-0.20, -0.25, -0.30):
    print(f"  y {y:+.2f}: " + " ".join(f"x{x:.2f}:" + cell("right", (x, y, 0.0137), (0, 0, -1), (0, 1, 0))[0] + "/" + cell("right", (x, y, 0.10), (0, 0, -1), (0, 1, 0))[0] for x in (0.16, 0.22, 0.28, 0.34)))
