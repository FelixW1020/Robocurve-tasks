"""Hand matched to a cone wall (slope SLOPE from vertical) at its top rim, at wall azimuth AZ (deg from +x, the wall's
outward normal), leaning TH deg within the wall's tangent plane. Highest and lowest tool point, both arms."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from yam_arena.constants import READY
SEEDS = [list(READY)] + F.SEEDS
SLOPE = math.radians(14.5)

def frame(az, th, flip=False):
    a = math.radians(az)
    n = np.array([math.cos(a), math.sin(a), 0.0])            # outward horizontal
    t = np.array([-math.sin(a), math.cos(a), 0.0])           # tangent
    down = -np.array([0, 0, 1.0]) * math.cos(SLOPE) + n * math.sin(SLOPE)   # down the wall (outward as it goes down)
    normal = n * math.cos(SLOPE) + np.array([0, 0, 1.0]) * math.sin(SLOPE)  # wall's outward normal
    ap = down * math.cos(math.radians(th)) + t * math.sin(math.radians(th))
    return F.frame(ap, -normal if flip else normal)

def span(arm, x, y, R, zs=(0.20, 0.14, 0.26, 0.32, 0.08), dz=0.01, hi=0.60):
    start = None
    for z in zs:
        for s in SEEDS:
            q, pe, re = F.solve(arm, (x, y, z), R, s, iters=100)
            if pe < 1.0 and re < 1.0:
                start = (z, q); break
        if start: break
    if not start: return None
    z, q = start; zl, ql = z, q
    while z + dz <= hi:
        q2, pe, re = F.solve(arm, (x, y, z + dz), R, q, iters=80)
        if not (pe < 1.0 and re < 1.0): break
        z, q = z + dz, q2
    while zl - dz >= 0.0:
        q2, pe, re = F.solve(arm, (x, y, zl - dz), R, ql, iters=80)
        if not (pe < 1.0 and re < 1.0): break
        zl, ql = zl - dz, q2
    return zl, z

arm = sys.argv[1]
ths = [float(v) for v in sys.argv[2].split(",")]
azs = [float(v) for v in sys.argv[3].split(",")]
ys = (-0.30, -0.20, -0.10, 0.0, 0.10) if arm == "right" else (0.30, 0.20, 0.10, 0.0, -0.10)
for az in azs:
    for th in ths:
        for flip in (False, True):
            rows, any_ = [], False
            for x in (0.18, 0.26, 0.34, 0.42):
                row = []
                for y in ys:
                    r = span(arm, x, y, frame(az, th, flip))
                    any_ = any_ or r is not None
                    row.append("    .    " if r is None else f"{r[0]:.2f}-{r[1]:.2f}")
                rows.append(f"  x {x:.2f}: " + " ".join(row))
            if any_:
                print(f"-- {arm} wall azimuth {az:.0f}, tangential lean {th:.0f}, flip {flip}   (y {ys[0]}..{ys[-1]})", flush=True)
                print("\n".join(rows), flush=True)
