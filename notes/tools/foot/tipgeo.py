import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as A
from ikh import frame
from ikh import best, seeds
R = frame((1, 0, 0), (0, -1, 0))
p = np.array([0.45, 0.11, 0.20])
q, pe, re = best("right", p, R, seeds)
print("ik", pe, re)
for grip in (0.0, 0.05):
    pts = A.arm_points("right", q, grip)
    tcp = p + [0, 0, F.TOP]
    for n in ("tip_left", "tip_right", "gripper", "link5"):
        d = pts[n] - tcp
        print(grip, n, "x", np.round([d[:, 0].min(), d[:, 0].max()], 3), "y", np.round([d[:, 1].min(), d[:, 1].max()], 3), "z", np.round([d[:, 2].min(), d[:, 2].max()], 3))
    both = np.vstack([pts["tip_left"], pts["tip_right"]]) - tcp
    # top surface profile along x
    for x0 in (-0.06, -0.04, -0.02, 0.0, 0.01):
        m = (both[:, 0] > x0 - 0.006) & (both[:, 0] < x0 + 0.006)
        print("   x", x0, "top z", round(float(both[m, 2].max()), 4) if m.any() else None, "y span", np.round([both[m, 1].min(), both[m, 1].max()], 3) if m.any() else None)
