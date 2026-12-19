"""Left pick: are the pick, the pose 7.5 cm back, the lift and the hold reachable, and from which seeds?"""
import math, os, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from yam_arena import task_file, ik, station
task_dir = sys.argv[1]
if len(sys.argv) > 2: os.environ["HONE_LOT"] = sys.argv[2]
sys.path.insert(0, task_dir)
T = task_file.load(os.path.join(task_dir, "task.py")).module
import demo as D
P = D.plan(T)
up = np.array([0, 0, 1.0])
def show(tag, arm, p, R):
    r = F.reach(arm, p - np.array([0, 0, T.TOP]), R)
    print(f"{tag:28s} {arm} p={np.round(p - [0,0,T.TOP],3)} err {r[0]:.1f} mm {r[1]:.1f} deg room {r[2]:.2f} q={np.round(r[3],2).tolist()}")
    return r
hold_p, hold_r = P["l_hold"][:3, 3], P["l_hold"][:3, :3]
for back in (0.0, 0.04, 0.075):
    show(f"left pick back {back}", "left", P["l_pick"] - back * P["l_rot"][:, 2], P["l_rot"])
lift = np.array([P["l_pick"][0], P["l_pick"][1], hold_p[2] - 0.06])
show("left lift", "left", lift, P["l_rot"])
show("left hold+4", "left", hold_p + 0.04 * up, hold_r)
show("left hold", "left", hold_p, hold_r)
for back in (0.0, 0.075):
    show(f"right pick back {back}", "right", P["r_pick"] - back * P["r_rot"][:, 2], P["r_rot"])
show("right park", "right", P["park"][0], P["park"][1])
