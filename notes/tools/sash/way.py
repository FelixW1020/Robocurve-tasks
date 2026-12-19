import math, sys
import numpy as np
TOOLS = "/Users/felixwang1020/benchmark-tasks/notes/tools"; TASK = "/Users/felixwang1020/wt-sash/tasks/tilt-window-sash-back-in"
sys.path[:0] = [TOOLS, TASK]
import fastik as F, task as T, demo as M
from yam_arena.task_file import TABLE_TOP
TOP = TABLE_TOP["station"]; piv = np.array(T.PIVOT); off = np.array([0, 0, TOP])
p, R = M.fork(piv, 1, T.START_TILT, M.opening(T.START_TILT), drop=0.006, back=0.06)
q0 = F.reach("left", p - off, R)[3]
print("pre tcp", np.round(p - off, 3))
for dx in (0.0, -0.03, -0.06, -0.09):
    row = []
    for dz in (0.04, 0.06, 0.08, 0.10, 0.12, 0.14):
        q, pe, re_ = F.solve("left", p + np.array([dx, 0, dz]) - off, R, q0)
        room = float(np.minimum(q - F.LOWER, F.UPPER - q).min())
        row.append(f"dz{dz:.2f}:{'ok %.2f' % room if pe < 1 and re_ < 1 else 'x'}")
    print(f"dx {dx:+.2f}  " + "  ".join(row))
# also: a hand with the same fork frame but pitched less (more upright) high above the rail's end
for phi in (60, 45, 30):
    for back in (0.06, 0.10, 0.14):
        pp, RR = M.fork(piv, 1, T.START_TILT, M.opening(T.START_TILT), drop=0.006, back=back, phi=math.radians(phi))
        r = F.reach("left", pp - off, RR)
        print(f"phi {phi} back {back}: tcp {np.round(pp - off, 3)} {'ok room %.2f' % r[2] if r[0] < 1 and r[1] < 1 else 'x'} q {np.round(r[3], 2)}")
