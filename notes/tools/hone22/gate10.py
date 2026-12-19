"""Pick poses: every joint solution, and how low each arm link then is (cm above the table / board)."""
import math, os, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as A
from yam_arena import task_file, ik
task_dir = sys.argv[1]
if len(sys.argv) > 2: os.environ["HONE_LOT"] = sys.argv[2]
sys.path.insert(0, task_dir)
T = task_file.load(os.path.join(task_dir, "task.py")).module
import demo as D
P = D.plan(T)
r = T.BOARD_RECT
def lows(arm, q, grip):
    pts = A.arm_points(arm, q, grip=grip, skip=("link1",))
    out = {}
    for n, p in pts.items():
        over = (p[:, 0] >= r[0]) & (p[:, 0] <= r[1]) & (p[:, 1] >= r[2]) & (p[:, 1] <= r[3])
        h = np.where(over, p[:, 2] - T.TOP - T.BOARD_TOP, p[:, 2] - T.TOP)
        out[n] = round(100 * float(h.min()), 1)
    return out
for tag, arm, p, R, g in (("left pick", "left", P["l_pick"], P["l_rot"], 0.3), ("left back", "left", P["l_pick"] - 0.075 * P["l_rot"][:, 2], P["l_rot"], 0.64),
                          ("right pick", "right", P["r_pick"], P["r_rot"], 0.2), ("right back", "right", P["r_pick"] - 0.075 * P["r_rot"][:, 2], P["r_rot"], 0.55)):
    sols = F.reach(arm, p - np.array([0, 0, T.TOP]), R, all_=True)
    print(tag, "tool z", round(100 * (p[2] - T.TOP), 1), "solutions", len(sols))
    for s in sols:
        print("   room", round(s[2], 2), "q", np.round(s[3], 2).tolist(), lows(arm, s[3], g))
