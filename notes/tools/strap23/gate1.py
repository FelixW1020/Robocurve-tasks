"""Offline gate 1: reach for the cutter hand (forward-leaning, closing along y) and the holding hand.
    PYTHONPATH=<yampkg> python gate1.py"""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
ZT = 0.019 + 0.0762          # carton top above the table
D = 0.115                    # toe to pinch along the cutter's axis
def best(arm, p, app, n):
    out = None
    for sgn in (1, -1):
        r = F.reach(arm, np.asarray(p, float), F.frame(app, sgn * np.asarray(n, float)))
        good = r[0] < 1.0 and r[1] < 1.0
        if out is None or (good, r[2]) > (out[0], out[1][2]):
            out = (good, r, sgn)
    return out
def cell(arm, p, app, n):
    g, r, s = best(arm, p, app, n)
    return f"{r[2]:4.2f}{'+' if s > 0 else '-'}" if g else " --  "
print("RIGHT hand holding the cutter: rows theta (deg below level), cols x of the toe; y_c given; joint room (rad), -- = no pose")
for yc in (-0.10, -0.06, -0.02, 0.03):
    print(f" y_c {yc:+.2f}   toe x:  " + "  ".join(f"{x:.2f}" for x in (0.22, 0.26, 0.30, 0.34, 0.38, 0.42, 0.46, 0.50)))
    for th in (10, 15, 20, 25, 35, 45):
        t = math.radians(th); app = (math.cos(t), 0, -math.sin(t))
        row = []
        for xt in (0.22, 0.26, 0.30, 0.34, 0.38, 0.42, 0.46, 0.50):
            p = (xt - D * math.cos(t), yc, ZT + D * math.sin(t) + 0.012)
            row.append(cell("right", p, app, (0, 1, 0)))
        print(f"   th {th:2d}        " + " ".join(row))
print("LEFT hand pressing the strap with closed fingertips: rows lean (deg out to its own side), cols x; y_h given")
for yh in (0.00, 0.03, 0.06, 0.09):
    print(f" y_h {yh:+.2f}   x:      " + "  ".join(f"{x:.2f}" for x in (0.26, 0.30, 0.34, 0.38, 0.42, 0.46)))
    for ln in (0, 20, 35, 50):
        a = math.radians(ln); app = np.array((0, -math.sin(a), -math.cos(a)))
        for cl, tag in (((1, 0, 0), "x"), ((0, math.cos(a), -math.sin(a)), "y")):
            row = [cell("left", np.array((x, yh, ZT + 0.001)) - app * 0.0127, app, cl) for x in (0.26, 0.30, 0.34, 0.38, 0.42, 0.46)]
            print(f"   lean {ln:2d} cl {tag}  " + " ".join(row))
print("RIGHT hand straight down over a holder (closing y or x), tool z 0.128 and 0.20")
for z in (0.128, 0.20):
    for y in (-0.20, -0.26, -0.32):
        print(f"  z {z} y {y:+.2f}: " + " ".join(f"x{x:.2f}:" + cell("right", (x, y, z), (0, 0, -1), (0, 1, 0)) + "/" + cell("right", (x, y, z), (0, 0, -1), (1, 0, 0)) for x in (0.18, 0.24, 0.30, 0.36)))
