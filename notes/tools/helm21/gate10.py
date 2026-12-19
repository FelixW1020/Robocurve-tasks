import sys, math, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, ".")
import fastik as F, helmkit as K, demo as D
HX = 0.28
for dip, phi in itertools.product((20, 30), (30, 50)):
    D.DIP, D.PHI = math.radians(dip), math.radians(phi)
    g, R = D.rim_hold(K); d = R[:, 2]
    for sx, sy in itertools.product((0.20, 0.23, 0.26, 0.30), (0.19, 0.21, 0.24)):
        c0 = K.on_post((sx, sy, 0.0))[0]; seat = K.seated_pose((HX, 0, 0))[0]
        pts = [c0 + g - 0.06 * d + (0, 0, 0.01), c0 + g, c0 + g + (0, 0, 0.075), np.array([c0[0], c0[1], seat[2] + 0.09]) + g, seat + g + (0, 0, 0.09), seat + g, seat + g - 0.08 * d]
        rooms, seed = [], None
        for p in pts:
            r = F.reach("right", tuple(p), R, seeds=([seed] if seed is not None else []) + F.SEEDS)
            rooms.append(r[2] if (r[0] < 1 and r[1] < 1) else -1); seed = r[3] if rooms[-1] > 0 else seed
        print(f"dip{dip} phi{phi} stand ({sx},{sy}):", " ".join(f"{v:.2f}" for v in rooms))
