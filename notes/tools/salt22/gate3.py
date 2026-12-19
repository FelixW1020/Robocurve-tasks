"""Reach for the walk at x 0.30 to 0.70 (left arm; the right is its mirror image): lip over a 3 x 3 grid of the left
paver at several pitches, pads above and below the handle."""
import math, sys, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from gate1 import R_inline, L, PAVE
SEEDS = F.SEEDS[:8]
X0 = float(sys.argv[1]); H = float(sys.argv[2])
for pitch in (-10, 0, 12, 20):
    print("pitch (lip down +)", pitch, flush=True)
    for cx, cy in itertools.product((X0 + 0.06, X0 + 0.20, X0 + 0.34), (0.05, 0.20, 0.35)):
        out = []
        for yw in (-60, -40, -20, 0, 20, 40, 60):
            R, d = R_inline(math.radians(yw), math.radians(pitch), True)
            p = np.array([cx, cy, PAVE + H]) - L * d
            r = F.reach("left", p, R, seeds=SEEDS)
            if F.ok(r): out.append(f"{yw}:{r[2]:.2f}")
        print(f"  lip ({cx:.2f},{cy:+.2f}) yaw:room  {' '.join(out) or '--'}", flush=True)
