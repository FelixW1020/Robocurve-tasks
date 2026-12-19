import math, os, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F, cap as C
from yam_arena import task_file
TASK = "/Users/felixwang1020/wt-door22/tasks/lock-a-trailer-doors-lock-rod/task.py"
def study(arm, p, Rr, f, label):
    base = F.BASES[arm]; out = []
    for r in F.reach(arm, p, Rr, all_=True):
        if not F.ok(r, 0.05): continue
        q = r[3]; pp, R, axes, origins = F.fk(q, base)
        tau_f = np.array([np.dot(np.cross(ax, pp - o), f) for ax, o in zip(axes, origins)])
        g = C.gravity_torques(q, base); tot = g + tau_f
        use = np.abs(tot) / C.LIM; defl = tau_f / C.KST
        out.append((use.max(), int(use.argmax()) + 1, np.degrees(np.abs(defl)).max(), r[2], np.round(tot, 1)))
    if not out: return f"{label}: no pose"
    b = min(out, key=lambda o: o[0])
    return f"{label}: worst joint j{b[1]} at {100*b[0]:.0f}% of its limit, largest extra joint wind-up {b[2]:.0f} deg, joint room {b[3]:.2f}, torques {b[4]}"
for lot in ("A", "B"):
    os.environ["DOOR_LOT"] = lot
    T = task_file.load(TASK).module; K = T.K
    d0 = np.array([T.ORIGIN[0], T.ORIGIN[1], 0.0]); print("== layout", lot)
    for TPEAK in (10.0,):
        for th in (20, 10, 5, 0, -0.5):
            torque = TPEAK * max(0.0, (20 - th) / 20)
            # split: right fingertips push at the tip (lever 0.34) with up to 15 N, left grip at 0.20 takes the rest
            for split in ("one", "two"):
                lev_l, lev_r = 0.20, 0.34
                Fr = 0.0 if split == "one" else min(15.0, torque / lev_r * 0.5)
                Fl = (torque - Fr * lev_r) / lev_l
                p, a, up, along = K.grip_pose(d0, th, 0.0, lev_l); p2 = K.grip_pose(d0, th - 1, 0.0, lev_l)[0]; d = (p2 - p) / np.linalg.norm(p2 - p)
                lift = 5.4 + 0.5 * Fr
                msgs = []
                for sign in (1, -1):
                    msgs.append(study("left", p, F.frame(a, sign * up), Fl * d + np.array([0, 0, lift]), f"  th {th:5.1f} T {torque:4.1f} N m [{split}] left {Fl:4.1f} N push + {lift:4.1f} N lift (closing {'+' if sign>0 else '-'}up)"))
                print(min(msgs, key=lambda s: ("no pose" in s, s.split("at ")[1] if " at " in s else "")))
                if split == "two":
                    pr, ar, upr, alr = K.grip_pose(d0, th, 0.0, lev_r); pr2 = K.grip_pose(d0, th - 1, 0.0, lev_r)[0]; dr = (pr2 - pr) / np.linalg.norm(pr2 - pr)
                    best = None
                    for appr in (dr, (dr + np.array([0, 0, -0.5])) / np.linalg.norm(dr + np.array([0, 0, -0.5]))):
                        for cl in ((0, 0, 1), (0, 1, 0)):
                            s = study("right", pr - 0.012 * dr, F.frame(appr, cl), Fr * dr, f"        right fingertips push {Fr:4.1f} N at the tip")
                            if "no pose" not in s and (best is None or s < best): best = s
                    print(best or "        right: no pose")
