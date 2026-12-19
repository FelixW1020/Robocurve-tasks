"""Reach map for a front-approach hold (pads medial/lateral, closing axis y) for each arm and leg side."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from yam_arena import ik
from yam_arena.constants import READY
from gate1 import frame

def best(arm, p, R, seeds):
    b = None
    for s in seeds:
        q, pe, re = F.solve(arm, p, R, s, iters=250)
        if b is None or pe + 3 * re < b[1] + 3 * b[2]:
            b = (q, pe, re)
    return b

rng = np.random.default_rng(1)
seeds = [np.array(READY, float)] + [np.clip(np.array(READY) + rng.normal(0, 0.6, 6), ik.LOWER, ik.UPPER) for _ in range(5)]
for arm, y in (("right", -0.10), ("right", 0.10), ("left", 0.10)):
    for cl in ((0, 1, 0), (0, -1, 0)):
        print(f"\n{arm} arm, leg y {y:+.2f}, closing {cl}: rows z, cols x; cell = best alpha (ok if pos<3mm, rot<2deg) / joint room")
        xs = [0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]
        print("   z\\x " + " ".join(f"{x:9.2f}" for x in xs))
        for z in (0.40, 0.35, 0.30, 0.25, 0.20, 0.15):
            row = []
            for x in xs:
                cell = "   --    "
                for alpha in (75, 60, 45, 30, 15, 0):
                    a = math.radians(alpha)
                    R = frame((math.sin(a), 0, -math.cos(a)), cl)
                    q, pe, re = best(arm, np.array([x, y, z]), R, seeds)
                    if pe < 3 and re < 2:
                        room = float(np.minimum(q - ik.LOWER, ik.UPPER - q).min())
                        cell = f"a{alpha:2d}/r{room:.2f}"
                        break
                row.append(f"{cell:>9s}")
            print(f"  {z:.2f} " + " ".join(row))
