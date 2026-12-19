import sys, math, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog"); sys.path.insert(0, ".")
from yam_arena import task_file, station
from yam_arena.constants import READY
import fastik as F, armgeo as G
T = task_file.load("task.py").module
import helmkit as K, demo as D
hang = K.hang_frame(); rt = D.take_rot()
seat = K.seated_pose(T.head_pos())[0]
pp = T.post_pos()
OBS = np.vstack([K.helmet_points() + seat, K.head_points() + T.head_pos(),
                 np.array([[pp[0] + sx * K.POST[0] / 2, pp[1] + sy * K.POST[1] / 2, pp[2] + z] for sx in np.linspace(-1, 1, 7) for sy in np.linspace(-1, 1, 7) for z in np.linspace(0, K.POST[2], 8)])])
def path_gap(arm, qs, n=12):
    worst = 9
    for q0, q1 in zip(qs[:-1], qs[1:]):
        for s in np.linspace(0, 1, n):
            a = G.arm_points(arm, q0 + s * (q1 - q0), 0.4)
            worst = min(worst, min(np.sqrt(((p[:, None] - OBS[None]) ** 2).sum(-1)).min() for p in a.values()))
    return worst
for arm, side, kind, up in (("left", 1.0, "socket", D.SOCKET_UP), ("right", -1.0, "plug", D.PLUG_UP)):
    _, halves = K.strap_start(seat + K.divider(side))
    p = halves[kind][0] + hang @ np.array([-up, 0, 0])
    pre = p - D.BACK * rt[:, 2] + (0, 0, 0.01)
    h = D.Hand(arm, station.BASES[arm])
    qpre = D.best_ik(h, pre, rt)
    q0 = np.array(READY, float)
    print(arm, "direct:", round(1000 * path_gap(arm, [q0, qpre])), "mm")
    for dx, dy, dz in itertools.product((-0.10, -0.06, 0.0), (0.0, 0.05, 0.10), (0.04, 0.10)):
        st = pre + np.array([dx, side * dy, dz])
        h2 = D.Hand(arm, station.BASES[arm]); h2.q = qpre.copy()
        qs = D.best_ik(h2, st, rt)
        pe = np.linalg.norm(F.fk(qs, F.BASES[arm])[0] - st)
        if pe > 0.002: continue
        print(f"  via ({dx},{dy},{dz}): {1000 * path_gap(arm, [q0, qs, qpre]):.0f} mm")
