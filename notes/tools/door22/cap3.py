import math, os, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F, cap as C
from cap2 import study
from yam_arena import task_file
TASK = "/Users/felixwang1020/wt-door22/tasks/lock-a-trailer-doors-lock-rod/task.py"
ALPHA, LL, LR, FROM = 0.8, 0.20, 0.352, 15.0
for lot in ("A", "B"):
    os.environ["DOOR_LOT"] = lot
    T = task_file.load(TASK).module; K = T.K
    d0 = np.array([T.ORIGIN[0], T.ORIGIN[1], 0.0]); print("== layout", lot)
    for TPEAK in (10.0, 15.0, 20.0):
        for th, li in ((8, 0), (8, 4.5), (-0.6, 4.5), (-0.6, -0.5)):
            torque = TPEAK * max(0.0, (FROM - th) / FROM)
            Fr, Fl = ALPHA * torque / LR, (1 - ALPHA) * torque / LL
            p, a, up, along = K.grip_pose(d0, th, li, LL)
            lift = 5.4 if li > 0 else 0.0
            m = [study("left", p, F.frame(a, s * up), Fl * a + np.array([0, 0, lift]), f"  T {TPEAK:4.1f} th {th:4.1f} lift {li:3.1f}: left grip {Fl:4.1f} N + {lift:.1f} N up") for s in (1, -1)]
            print(min(m, key=lambda s: s.split(" at ")[1] if " at " in s else "999"))
            pr, ar, upr, alr = K.grip_pose(d0, th, li, LR)
            m = [study("right", pr - 0.02 * ar, F.frame(ar, s * upr), Fr * ar, f"        right push {Fr:4.1f} N at the tip") for s in (1, -1)]
            print(min(m, key=lambda s: s.split(" at ")[1] if " at " in s else "999"))
