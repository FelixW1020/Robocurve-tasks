"""Which IK branch carries each hand's fork pose from the first pose through the whole lift and push?"""
import math, sys
import numpy as np
TOOLS = "/Users/felixwang1020/benchmark-tasks/notes/tools"; TASK = "/Users/felixwang1020/wt-sash/tasks/tilt-window-sash-back-in"
sys.path[:0] = [TOOLS, TASK]
import fastik as F, task as T, demo as M
from yam_arena.task_file import TABLE_TOP
TOP = TABLE_TOP["station"]; piv = np.array(T.PIVOT); off = np.array([0, 0, TOP])
for name, side in (("left", 1), ("right", -1)):
    p, R = M.fork(piv, side, T.START_TILT, M.opening(T.START_TILT), drop=0.006, back=0.06)
    sols = F.reach(name, p - off, R, all_=True)
    print(name, "solutions at the first pose:", len(sols))
    for pe, re_, room, q0 in sols:
        q = q0.copy(); worst = room; ok = True; where = None
        for td in np.arange(90, -8.5, -1.5):
            t = math.radians(td); w = M.opening(t) if td > 12 else 0.05
            p, R = M.fork(piv, side, t, w)
            q, pe2, re2 = F.solve(name, p - off, R, q, iters=60)
            rm = float(np.minimum(q - F.LOWER, F.UPPER - q).min())
            if pe2 > 1 or re2 > 1: ok = False; where = td; break
            worst = min(worst, rm)
        print("   q0", np.round(q0, 3), "first room %.2f" % room, "-> tracks whole arc" if ok else f"-> FAILS at tilt {where}", "min room %.2f" % worst)
