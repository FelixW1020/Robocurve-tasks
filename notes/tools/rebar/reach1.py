"""Reach of a hand holding a rebar cap by its neck. Closing axis level (along y), the hand leaning LEAN degrees from
straight down toward +x (fingers pointing away from the robot and down). Prints the tool-point height range."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from yam_arena.constants import READY
SEEDS = [list(READY)] + F.SEEDS
def frame(lean, flip=False, phi=0.0):
    h = np.array([math.cos(phi), math.sin(phi), 0.0]); side = np.array([-math.sin(phi), math.cos(phi), 0.0])
    a = math.radians(lean)
    return F.frame(-np.array([0, 0, 1.0]) * math.cos(a) + h * math.sin(a), -side if flip else side)
def span(arm, x, y, R, zs=(0.12, 0.08, 0.16, 0.20, 0.05, 0.26), dz=0.01, zmin=0.01):
    for z in zs:
        for s in SEEDS:
            q, pe, re = F.solve(arm, (x, y, z), R, s, iters=100)
            if pe < 1.0 and re < 1.0:
                z0, q0 = z, q
                while z + dz <= 0.6:
                    q2, pe, re = F.solve(arm, (x, y, z + dz), R, q, iters=80)
                    if not (pe < 1.0 and re < 1.0): break
                    z, q = z + dz, q2
                zl, q = z0, q0
                while zl - dz >= zmin:
                    q2, pe, re = F.solve(arm, (x, y, zl - dz), R, q, iters=80)
                    if not (pe < 1.0 and re < 1.0): break
                    zl, q = zl - dz, q2
                return zl, z
    return None
if __name__ == "__main__":
    print("bases", {k: [round(float(c), 3) for c in v] for k, v in F.BASES.items()}, "table top", F.TOP)
    xs = (0.16, 0.20, 0.24, 0.28, 0.32, 0.36)
    for arm, ys in (("right", (-0.30, -0.22, -0.15, -0.08, 0.0, 0.08)), ("left", (0.30, 0.22, 0.15, 0.08, 0.0, -0.08))):
        for lean in (0, 25, 45, 65, 85, 90):
            print(f"{arm} lean {lean}: x " + " ".join(f"{x:.2f}" for x in xs))
            for y in ys:
                row = []
                for x in xs:
                    best = None
                    for flip in (False, True):
                        r = span(arm, x, y, frame(lean, flip))
                        if r and (best is None or (r[1] - r[0]) > (best[1] - best[0])): best = r
                    row.append("    .    " if best is None else f"{best[0]:.2f}-{best[1]:.2f}")
                print(f"   y {y:+.2f}: " + " ".join(row), flush=True)
