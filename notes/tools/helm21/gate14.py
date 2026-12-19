import sys, math, itertools, os
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog"); sys.path.insert(0, ".")
from yam_arena import task_file
from yam_arena.constants import READY
import fastik as F, armgeo as G
T = task_file.load("task.py").module
import helmkit as K, demo as D
hang = K.hang_frame(); rt = D.take_rot()
seat = K.seated_pose(T.head_pos())[0]
HH = 0.135; RIMZ = HH - 0.0549
def post_pts(pp):
    return np.array([[pp[0] + sx * K.POST[0] / 2, pp[1] + sy * K.POST[1] / 2, T.TOP + z] for sx in np.linspace(-1, 1, 7) for sy in np.linspace(-1, 1, 7) for z in np.linspace(0, HH, 8)])
_, halves = K.strap_start(seat + K.divider(1.0))
p = halves["socket"][0] + hang @ np.array([-D.SOCKET_UP, 0, 0])
def tbl(v): return (v[0], v[1], v[2] - T.TOP)
g, R = D.rim_hold(K); d = R[:, 2]
Lr = np.vstack(list(G.arm_points("left", np.array(READY, float), 1.0, skip=()).values()))
qp = np.array(READY, float); qp[0] += D.PARK
Lp = np.vstack(list(G.arm_points("left", qp, 1.0, skip=()).values()))
for stand in ((0.20, 0.22), (0.22, 0.24), (0.24, 0.24), (0.24, 0.26), (0.26, 0.24), (0.22, 0.26)):
    PW = post_pts(stand)
    gaps = []
    for pt in (p, p - D.BACK * rt[:, 2] + (0, 0, 0.01), p + np.array([-0.05, 0.004, 0.03])):
        r = F.reach("left", tbl(pt), rt)
        a = G.arm_points("left", r[3], 0.4)
        gaps.append(min(np.sqrt(((pts[:, None] - PW[None]) ** 2).sum(-1)).min() for pts in a.values()))
    c0 = np.array([stand[0], stand[1], RIMZ])
    hw = K.helmet_points() + c0 + (0, 0, T.TOP)
    g0 = np.sqrt(((Lr[:, None] - hw[None]) ** 2).sum(-1)).min()
    hup = K.helmet_points() + np.array([stand[0], stand[1], T.TOP + seat[2] - T.TOP + 0.09])
    g1 = np.sqrt(((Lp[:, None] - hup[None]) ** 2).sum(-1)).min()
    pts = [c0 + g - 0.06 * d + (0, 0, 0.01), c0 + g, np.array([stand[0], stand[1], seat[2] - T.TOP + 0.09]) + g, np.array([0.15, 0.0, seat[2] - T.TOP + 0.09]) + g, seat - (0, 0, T.TOP) + g + (0, 0, 0.09), seat - (0, 0, T.TOP) + g]
    rooms, seed = [], None
    for q in pts:
        r = F.reach("right", tuple(q), R, seeds=([seed] if seed is not None else []) + F.SEEDS)
        rooms.append(r[2] if (r[0] < 1 and r[1] < 1) else -1); seed = r[3] if rooms[-1] > 0 else seed
    print(f"stand {stand}: left arm to stand at grasp/pre/out {[round(1000*v) for v in gaps]} mm; helmet on stand to resting left arm {1000*g0:.0f} mm; lifted helmet to parked left arm {1000*g1:.0f} mm; right rooms", " ".join(f"{v:.2f}" for v in rooms))
