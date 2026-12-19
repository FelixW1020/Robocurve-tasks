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
for th in (0, 5, 10):
    t = math.radians(th); app = np.array((math.cos(t), 0, -math.sin(t))); up = np.array((math.sin(t), 0, math.cos(t)))
    print(f"th {th}: right hand, pinch z above table; cols x 0.16..0.40")
    for z, ys in ((0.110, (-0.19, -0.16)), (0.137, (-0.19, -0.10, -0.03, 0.0)), (0.17, (-0.19, -0.03))):
        for y in ys:
            print(f"   z {z:.3f} y {y:+.2f}  " + " ".join(cell("right", (x, y, z), app, up)[0] for x in (0.16, 0.20, 0.24, 0.28, 0.32, 0.36, 0.40)))
# clearance: right hand at the cut (tool origin x_s-0.023), left pressing at y_h
a = math.radians(35); appL = np.array((0, -math.sin(a), -math.cos(a)))
for xs in (0.325, 0.455):
    for yh, yc in ((0.045, -0.03), (0.035, -0.03), (0.05, -0.02)):
        for th in (0, 8):
            t = math.radians(th); app = np.array((math.cos(t), 0, -math.sin(t))); up = np.array((math.sin(t), 0, math.cos(t)))
            cr, qr = cell("right", (xs - 0.023 - 0.085, yc, ZT + 0.042), app, up)
            cl, ql = cell("left", np.array((xs, yh, ZT + 0.001)) - appL * 0.0127, appL, (1, 0, 0))
            cc = "-"
            if qr is not None and ql is not None:
                A = G.arm_points("left", ql, 0.1); B = G.arm_points("right", qr, 0.1); c = G.closest(A, B); cc = f"{c[0]*1000:.0f} mm {c[1:]}"
            print(f"xs {xs} yh {yh} yc {yc} th {th}: right {cr} left {cl} arm-arm {cc}")
