"""Offline gate: reach and arm-to-arm clearance for the house-of-cards poses.
    PYTHONPATH=<yampkg> python gate1.py"""
import math, sys, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as G
W, L = 0.0635, 0.0889
AP, AQ = math.radians(18), math.radians(22)
def pose(hand, a):
    if hand == "left":   # holds P: card top leans to +y; the hand leans out to +y
        app = (0, -math.sin(a), -math.cos(a)); n = np.array([0, math.cos(a), -math.sin(a)])
    else:
        app = (0, math.sin(a), -math.cos(a)); n = np.array([0, math.cos(a), math.sin(a)])
    return app, n
def best(arm, p, app, n):
    out = None
    for sgn in (1, -1):
        R = F.frame(app, sgn * n)
        r = F.reach(arm, np.asarray(p, float), R)
        good = r[0] < 1.0 and r[1] < 1.0
        if out is None or (good, r[2]) > (out[0], out[1][2]):
            out = (good, r, sgn)
    return out
def show(tag, arm, p, app, n):
    g, r, sgn = best(arm, p, app, n)
    print(f"  {tag:34s} {arm:5s} p=({p[0]:.3f},{p[1]:+.3f},{p[2]:.3f}) {'ok ' if g else 'NO '} room {r[2]:5.2f} err {r[0]:.1f}mm sgn {sgn:+d}")
    return (r[3] if g else None)
for zm in (0.021, 0.038):
  for x0 in (0.22, 0.26, 0.30):
    for c in (0.031,):
        s = 0.025
        print(f"== zm {zm} x0 {x0} c {c}")
        topP, topQ = zm + L * math.cos(AP), zm + L * math.cos(AQ)
        appL, nL = pose("left", AP); appR, nR = pose("right", AQ)
        xl, xr = x0 + W + s / 2, x0 + s / 2
        qs = {}
        for name, yr in (("frame1", c), ("frame2", -c)):
            qs[name, "L"] = show(f"P at {name}", "left", (xl, yr, topP + 0.002), appL, nL)
            qs[name, "R"] = show(f"Q at {name}", "right", (xr, yr - 0.002, topQ + 0.002), appR, nR)
            show(f"P at {name} lifted 16", "left", (xl, yr, topP + 0.018), appL, nL)
            show(f"Q at {name} lifted 16", "right", (xr, yr, topQ + 0.018), appR, nR)
            if qs[name, "L"] is not None and qs[name, "R"] is not None:
                a = G.arm_points("left", qs[name, "L"], 0.1); b = G.arm_points("right", qs[name, "R"], 0.1)
                print("     arm-arm closest", [round(G.closest(a, b)[0] * 1000)] + list(G.closest(a, b)[1:]))
        for yh in (0.13, 0.17, 0.21):
            show(f"P in holder y {yh}", "left", (xl, yh, topP + 0.006), appL, nL)
            show(f"P in holder lifted", "left", (xl, yh, topP + 0.022), appL, nL)
            show(f"Q in holder y {-yh}", "right", (xr, -yh, topQ + 0.006), appR, nR)
            show(f"Q in holder lifted", "right", (xr, -yh, topQ + 0.022), appR, nR)
        # roof: level hand pointing -y (left) or +y (right), fingers one above the other
        zr = zm + L * math.cos(AP) + 0.0003
        xc = x0 + s + W / 2
        for arm, app, ytool in (("left", (0, -1, 0), c + (L - 2 * c) / 2 - 0.010), ("right", (0, 1, 0), -(c + (L - 2 * c) / 2 - 0.010))):
            for tag, x, z in (("roof place", xc, zr), ("roof place +15", xc, zr + 0.015), ("roof block x+.12", xc + 0.12, zr + 0.02), ("roof block x+.09", xc + 0.09, zr + 0.02), ("roof block x-.12", xc - 0.12, zr + 0.02)):
                show(tag, arm, (x, ytool, z), app, np.array([0, 0, 1.0]))
