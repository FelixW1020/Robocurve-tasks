import sys, math, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog"); sys.path.insert(0, ".")
from yam_arena import task_file, station
from yam_arena.constants import READY
import fastik as F, armgeo as G
T = task_file.load("task.py").module
import helmkit as K, demo as D
g, R = D.rim_hold(K); d = R[:, 2]
start = T.helmet_start()[0] + g
pre = start - 0.060 * d + (0, 0, 0.010)
pp = T.post_pos()
OBS = np.vstack([K.helmet_points() + T.helmet_start()[0], K.head_points() + T.head_pos()])
def path_gap(arm, qs, n=14):
    worst = 9
    for q0, q1 in zip(qs[:-1], qs[1:]):
        for s in np.linspace(0, 1, n):
            a = G.arm_points(arm, q0 + s * (q1 - q0), 0.6)
            worst = min(worst, min(np.sqrt(((p[:, None] - OBS[None]) ** 2).sum(-1)).min() for p in a.values()))
    return worst
h = D.Hand("right", station.BASES["right"])
qpre = D.best_ik(h, pre, R)
q0 = np.array(READY, float)
print("direct:", round(1000 * path_gap("right", [q0, qpre])), "mm; pre-grasp alone:", round(1000 * path_gap("right", [qpre, qpre], 1)))
for dx, dy, dz in itertools.product((-0.08, -0.04, 0.0), (-0.20, -0.14, -0.08), (0.0, 0.06, 0.12)):
    st = pre + np.array([dx, dy, dz])
    h2 = D.Hand("right", station.BASES["right"]); h2.q = qpre.copy()
    qs = D.best_ik(h2, st, R)
    if np.linalg.norm(F.fk(qs, F.BASES["right"])[0] - st) > 0.002: continue
    print(f"  via ({dx},{dy},{dz}): {1000 * path_gap('right', [q0, qs, qpre]):.0f} mm")
