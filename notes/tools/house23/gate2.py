"""Arm-to-arm clearance with the hands at the cards' extreme ends, for several staggers."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as G
W, L = 0.0635, 0.0889
AP, AQ = math.radians(18), math.radians(22)
def sol(arm, p, app, n):
    best = None
    for sgn in (1, -1):
        r = F.reach(arm, np.asarray(p, float), F.frame(app, sgn * n))
        if r[0] < 1 and r[1] < 1 and (best is None or r[2] > best[2]): best = r
    return best
appL, nL = (0, -math.sin(AP), -math.cos(AP)), np.array([0, math.cos(AP), -math.sin(AP)])
appR, nR = (0, math.sin(AQ), -math.cos(AQ)), np.array([0, math.cos(AQ), math.sin(AQ)])
for zm in (0.021, 0.038):
  for x0 in (0.24, 0.28):
    for s in (0.025, 0.030, 0.035):
        topP, topQ = zm + L * math.cos(AP), zm + L * math.cos(AQ)
        xl, xr = x0 + W + s - 0.004, x0 + 0.004
        line = f"zm {zm} x0 {x0} s {s}:"
        for name, yr in (("f1", 0.031), ("f2", -0.031)):
            for dyq in (0.0, -0.006):       # the right hand's card 6 mm short of contact
                l = sol("left", (xl, yr, topP + 0.002), appL, nL); r = sol("right", (xr, yr + dyq - 0.002, topQ + 0.002), appR, nR)
                if l is None or r is None: line += f" {name} unreachable"; continue
                c = G.closest(G.arm_points("left", l[3], 0.1), G.arm_points("right", r[3], 0.1))
                line += f" {name}{'' if dyq == 0 else 'a'} rooms {l[2]:.2f}/{r[2]:.2f} gap {c[0] * 1000:.0f}mm {c[1]}-{c[2]};"
        print(line)
