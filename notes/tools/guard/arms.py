import sys, math, os, numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
td = "/Users/felixwang1020/wt-guard/tasks/fit-an-edge-guard-on-a-chefs-knife"; sys.path.insert(0, td)
import fastik as F, armgeo as A
from yam_arena import station, task_file
T = task_file.load(td + "/task.py").module
import demo as D
np.set_printoptions(precision=3, suppress=True)
def box(pts): return np.round(pts.min(0) - [0,0,T.TOP], 3), np.round(pts.max(0) - [0,0,T.TOP], 3)
for sg, yg in ((0.07, 0.035), (0.108, 0.035), (0.108, 0.05), (0.14, 0.05)):
    D.S_GRIP, D.Y_GRIP = sg, yg
    P = D.plan(T)
    left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
    up = np.array([0, 0, 1.0])
    res = []
    for lname, lp, lr in (("l_over", P["l_pick"] + 0.07*up, P["l_rot"]), ("l_pick", P["l_pick"], P["l_rot"]), ("l_carry", P["l_carry"], P["l_carry_rot"])):
        ql = D.best_ik(left, lp, lr)
        for rname, (rp, rr) in (("r_lift", (P["r_pick"] + 0.07*up, P["r_rot"])), ("r_pick", (P["r_pick"], P["r_rot"])), ("r_pre", P["right_for"](T.K.GW + D.LEAD, D.YAW)), ("r_seat", P["right_for"](T.K.G_FOLD + D.SEAT_GAP, 0.0))):
            qr = D.best_ik(right, rp, rr)
            la = A.arm_points("left", ql, grip=0.3, skip=("link1",)); ra = A.arm_points("right", qr, grip=0.1, skip=("link1",))
            d = A.closest(la, ra)
            res.append(f"{lname}/{rname}: {100*d[0]:.1f}cm {d[1]}-{d[2]}")
    print(f"S_GRIP {sg} Y_GRIP {yg}:", "; ".join(res))
    ql = D.best_ik(left, P["l_pick"], P["l_rot"]); qr = D.best_ik(right, P["r_pick"] + 0.07*up, P["r_rot"])
    la = A.arm_points("left", ql, grip=0.3, skip=("link1",)); ra = A.arm_points("right", qr, grip=0.1, skip=("link1",))
    for n in ("link3", "link4", "link5", "gripper"):
        print("   L", n, *box(la[n]), "| R", n, *box(ra[n]))
