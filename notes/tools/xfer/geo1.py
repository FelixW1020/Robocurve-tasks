import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as A
from yam_arena.constants import READY

if __name__ == "__main__":
    # 1. READY pose: where is each arm (xy footprint of links 2..gripper), heights
    for arm in ("left", "right"):
        pts = A.arm_points(arm, READY, grip=1.0, skip=())
        allp = np.vstack(list(pts.values()))
        p, R, _, _ = F.fk(np.array(READY, float), F.BASES[arm])
        print(arm, "READY tcp", np.round(p - [0, 0, F.TOP], 3), "approach", np.round(R[:, 2], 2), "closing", np.round(R[:, 0], 2))
        for n, v in pts.items():
            print("   ", n, "x", np.round([v[:, 0].min(), v[:, 0].max()], 3), "y", np.round([v[:, 1].min(), v[:, 1].max()], 3), "z", np.round([v[:, 2].min() - F.TOP, v[:, 2].max() - F.TOP], 3))
    # 2. gripper geometry in the tool frame (tcp origin, z approach, x closing), fingers open and at 12 mm gap
    q = np.array(READY, float)
    for grip, lab in ((1.0, "open"), (0.13, "12mm")):
        pts = A.arm_points("right", q, grip=grip, skip=())
        p, R, _, _ = F.fk(q, F.BASES["right"])
        for n in ("gripper", "tip_left", "tip_right", "link5", "link4"):
            loc = (pts[n] - p) @ R
            print(lab, n, "x(closing)", np.round([loc[:, 0].min(), loc[:, 0].max()], 4), "y", np.round([loc[:, 1].min(), loc[:, 1].max()], 4), "z(approach)", np.round([loc[:, 2].min(), loc[:, 2].max()], 4))
    # finger pad cross-section: for the tips, slices along z (approach)
    pts = A.arm_points("right", q, grip=0.13, skip=())
    p, R, _, _ = F.fk(q, F.BASES["right"])
    for n in ("tip_left", "tip_right"):
        loc = (pts[n] - p) @ R
        for z0 in (-0.05, -0.04, -0.03, -0.02, -0.01, 0.0, 0.005, 0.010, 0.013):
            s = loc[np.abs(loc[:, 2] - z0) < 0.004]
            if len(s):
                print(n, "z", z0, "x", np.round([s[:, 0].min(), s[:, 0].max()], 4), "y", np.round([s[:, 1].min(), s[:, 1].max()], 4))
