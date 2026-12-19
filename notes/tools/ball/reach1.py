"""Gate item 2: how high can the right hand hold a ball for a drop, and can the left hand wait as a level 'ring'
round the fall line at the height a good ball comes back to?"""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from yam_arena.constants import READY
SEEDS = [list(READY)] + F.SEEDS

def lean_frame(phi, lean, flip=False):
    """Hand leaning `lean` deg from straight down toward heading phi, closing axis level."""
    h = np.array([math.cos(phi), math.sin(phi), 0.0]); side = np.array([-math.sin(phi), math.cos(phi), 0.0])
    a = math.radians(lean)
    return F.frame(-np.array([0, 0, 1.0]) * math.cos(a) + h * math.sin(a), -side if flip else side)

def span(arm, x, y, R, zs=(0.26, 0.20, 0.32, 0.14, 0.38, 0.10), dz=0.01):
    for z in zs:
        for s in SEEDS:
            q, pe, re = F.solve(arm, (x, y, z), R, s, iters=100)
            if pe < 1.0 and re < 1.0:
                z0, q0 = z, q
                while z + dz <= 0.7:
                    q2, pe, re = F.solve(arm, (x, y, z + dz), R, q, iters=80)
                    if not (pe < 1.0 and re < 1.0): break
                    z, q = z + dz, q2
                zl, q = z0, q0
                while zl - dz >= 0.03:
                    q2, pe, re = F.solve(arm, (x, y, zl - dz), R, q, iters=80)
                    if not (pe < 1.0 and re < 1.0): break
                    zl, q = zl - dz, q2
                return zl, z
    return None

pts = [(0.22, -0.10), (0.28, -0.10), (0.34, -0.10), (0.22, 0.0), (0.28, 0.0), (0.34, 0.0), (0.28, -0.20), (0.34, -0.20)]
print("D at:", pts)
print("RIGHT hand, leaning back (heading 0 = fingers point away and down), closing axis level")
for lean in (40, 55, 66):
    for phideg in (0, -30, 30):
        row = []
        for (x, y) in pts:
            best = None
            for flip in (False, True):
                r = span("right", x, y, lean_frame(math.radians(phideg), lean, flip))
                if r and (best is None or r[1] > best[1]): best = r
            row.append("    .    " if best is None else f"{best[0]:.2f}-{best[1]:.2f}")
        print(f"lean {lean} heading {phideg:+3d}: " + " ".join(row), flush=True)
print("LEFT hand as a level ring: approach level, pointing toward heading phi (-90 = to the right), closing axis level")
for phideg in (-90, -60, -120, -30, 0):
    for lean in (90, 75):
        row = []
        for (x, y) in pts:
            best = None
            for flip in (False, True):
                r = span("left", x, y, lean_frame(math.radians(phideg), lean, flip))
                if r and (best is None or r[1] - r[0] > best[1] - best[0]): best = r
            row.append("    .    " if best is None else f"{best[0]:.2f}-{best[1]:.2f}")
        print(f"heading {phideg:+4d} lean {lean}: " + " ".join(row), flush=True)
