"""cann23 reach gate 1: the taut-wrap path. Head upright, facing the robot (-x), axis at x 0.345, y 0."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def st(arm, p, R):
    r = F.reach(arm, p, R)
    return ("ok%.2f" % r[2]) if F.ok(r, 0.05) else ("lim%.2f" % r[2] if r[0] < 1 and r[1] < 1 else "--    ")

def Rdown(pitch, yaw=0.0, close="z"):
    """Hand pointing +x pitched down by pitch deg, yawed toward the centre by yaw deg (positive = toward -y)."""
    a, b = math.radians(pitch), math.radians(yaw)
    ap = (math.cos(a) * math.cos(b), -math.cos(a) * math.sin(b), -math.sin(a))
    cl = (0, 0, 1) if close == "z" else (-ap[1], ap[0], 0)
    return F.frame(ap, cl)

# waypoints for the LEFT hand (y > 0); right mirrored
WP = {"nose16": (0.246, 0.16, 0.153), "nose12": (0.246, 0.12, 0.153), "nose7": (0.246, 0.07, 0.153),
      "cheek": (0.30, 0.12, 0.20), "aboveear": (0.345, 0.095, 0.24), "behindhi": (0.385, 0.085, 0.24),
      "behindlo": (0.385, 0.085, 0.16), "behindlo2": (0.40, 0.085, 0.13)}
for close in ("z", "y"):
    for pitch in (0, 20, 35, 50, 65, 80):
        for yaw in (0, 20, -20):
            row = []
            for k, p in WP.items():
                l = st("left", p, Rdown(pitch, yaw, close))
                pr = (p[0], -p[1], p[2]); r = st("right", pr, Rdown(pitch, -yaw, close))
                row.append(f"{k}:{l}/{r}")
            print(f"close{close} pitch{pitch:2d} yaw{yaw:4d} ", " ".join(row))
