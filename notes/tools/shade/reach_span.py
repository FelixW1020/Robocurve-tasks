"""Highest tool point for a hand spanning the shade's top from outside: closing axis level, the hand leaning LEAN deg
from straight down toward heading PHI (fingers pointing along the heading and down)."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from yam_arena.constants import READY
SEEDS = [list(READY)] + F.SEEDS
def frame(phi, lean, flip):
    h = np.array([math.cos(phi), math.sin(phi), 0.0]); side = np.array([-math.sin(phi), math.cos(phi), 0.0])
    a = math.radians(lean)
    return F.frame(-np.array([0, 0, 1.0]) * math.cos(a) + h * math.sin(a), -side if flip else side)
def span(arm, x, y, R, zs=(0.26, 0.20, 0.32, 0.14, 0.38), dz=0.01):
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
                while zl - dz >= 0.05:
                    q2, pe, re = F.solve(arm, (x, y, zl - dz), R, q, iters=80)
                    if not (pe < 1.0 and re < 1.0): break
                    zl, q = zl - dz, q2
                return zl, z
    return None
arm = "right"
pts = [(0.24, -0.33), (0.30, -0.33), (0.24, -0.13), (0.30, -0.13), (0.36, -0.13), (0.30, -0.05), (0.30, 0.03)]
print("tool point at:", pts, flush=True)
for lean in (55, 66):
    for phideg in (0, 30, -30, 60, -60):
        row = []
        for (x, y) in pts:
            best = None
            for flip in (False, True):
                r = span(arm, x, y, frame(math.radians(phideg), lean, flip))
                if r and (best is None or r[1] > best[1]): best = r
            row.append("    .    " if best is None else f"{best[0]:.2f}-{best[1]:.2f}")
        print(f"lean {lean} heading {phideg:+3d}: " + " ".join(row), flush=True)
