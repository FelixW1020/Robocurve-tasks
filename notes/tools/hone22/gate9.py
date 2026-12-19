"""Left carry: which heights and rolls are reachable over the pick spot, half way, and over the pad?"""
import math, os, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from yam_arena import task_file, ik
task_dir = sys.argv[1]
if len(sys.argv) > 2: os.environ["HONE_LOT"] = sys.argv[2]
sys.path.insert(0, task_dir)
T = task_file.load(os.path.join(task_dir, "task.py")).module
import demo as D
P = D.plan(T)
hold_p, hold_r = P["l_hold"][:3, 3], P["l_hold"][:3, :3]
pick, r0 = P["l_pick"], P["l_rot"]
for name, xy in (("over pick", pick[:2]), ("half way", (pick[:2] + hold_p[:2]) / 2), ("over pad", hold_p[:2])):
    for z in (0.12, 0.17, 0.22, 0.27, 0.32, 0.40):
        row = []
        for f in (0.0, 0.33, 0.67, 1.0):
            R = ik.slerp_matrix(r0, hold_r, f)
            r = F.reach("left", np.array([xy[0], xy[1], z]), R)
            row.append(f"{r[2]:.2f}" if (r[0] < 1 and r[1] < 1 and r[2] > 0.03) else " -- ")
        print(f"{name:10s} z {z:.2f}: roll 0/30/60/90 -> {row}")
