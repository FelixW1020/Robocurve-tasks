import sys, math, itertools, os
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog"); sys.path.insert(0, ".")
from yam_arena import task_file
import fastik as F, armgeo as G
T = task_file.load("task.py").module
import helmkit as K, demo as D
hang = K.hang_frame(); rt = D.take_rot()
seat = K.seated_pose(T.head_pos())[0]
HPW = K.helmet_points() + seat
def post_pts(pp, hh=None):
    return np.array([[pp[0] + sx * K.POST[0] / 2, pp[1] + sy * K.POST[1] / 2, T.TOP + z] for sx in (-1, -0.5, 0, 0.5, 1) for sy in (-1, -0.5, 0, 0.5, 1) for z in np.linspace(0, K.POST[2] if hh is None else hh, 8)])
_, halves = K.strap_start(seat + K.divider(1.0))
p = halves["socket"][0] + hang @ np.array([-D.SOCKET_UP, 0, 0])
def tbl(v): return (v[0], v[1], v[2] - T.TOP)
for name, pt in (("grasp", p), ("pre-grasp", p - D.BACK * rt[:, 2] + (0, 0, 0.01)), ("out", p + np.array([-0.05, 0.004, 0.03]))):
    sols = F.reach("left", tbl(pt), rt, all_=True)
    for pe, re, room, q in sols:
        a = G.arm_points("left", q, 0.4)
        gh = {n: np.sqrt(((pts[:, None] - HPW[None]) ** 2).sum(-1)).min() for n, pts in a.items()}
        for stand, hh in (((0.17, 0.20), 0.195), ((0.17, 0.20), 0.135), ((0.17, 0.22), 0.135), ((0.17, 0.22), 0.195), ((0.19, 0.22), 0.135)):
            PW = post_pts(stand, hh)
            gp = {n: np.sqrt(((pts[:, None] - PW[None]) ** 2).sum(-1)).min() for n, pts in a.items()}
            kp = min(gp, key=gp.get)
            print(f"{name} room {room:.2f} q {np.round(q, 2)}: helmet {1000*min(gh.values()):.0f} mm ({min(gh, key=gh.get)}); stand {stand} h{hh}: {1000*gp[kp]:.0f} mm ({kp})")
