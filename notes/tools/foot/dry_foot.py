"""Play the demo's script without the simulator: IK error, joint room, arm-to-arm clearance, lowest arm point."""
import math, os, sys
import numpy as np
sys.path.insert(0, ".")
from yam_arena import ik, station, task_file
import demo as D
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import armgeo as A

mode = sys.argv[1] if len(sys.argv) > 1 else "full"
T = task_file.load("task.py").module
K = T.K
left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
room = {"left": (9.0, 0), "right": (9.0, 0)}
arms = (9.0, 0, None, None); low = (9.0, 0); step = 0
static = {n: K.place(T.knee_world(s), (0, 0, 0, 1), np.vstack([p for p, _ in K.leg_pieces()])) for n, s in T.SIDES.items()}
legmin = {n: (9.0, 0) for n in T.SIDES}
for _ in D.script(T, left, right, mode, idle_s=5):
    step += 1
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    for h in (left, right):
        r = float(np.minimum(h.q - ik.LOWER, ik.UPPER - h.q).min())
        if r < room[h.name][0]:
            room[h.name] = (r, step)
    if step % 4 == 0:
        a, b = A.arm_points("left", left.q, left.grip), A.arm_points("right", right.q, right.grip)
        d = A.closest(a, b)
        if d[0] < arms[0]:
            arms = (d[0], step, d[1], d[2])
        allp = np.vstack(list(a.values()) + list(b.values()))
        z = float(allp[:, 2].min()) - T.TOP
        if z < low[0]:
            low = (z, step)
        for n in T.SIDES:      # against each leg as if it hung (only meaningful for the leg that is not being lifted)
            dd = float(np.sqrt(((allp[::3, None] - static[n][None, ::2]) ** 2).sum(-1)).min())
            if dd < legmin[n][0]:
                legmin[n] = (dd, step)
print("steps", step, "worst IK mm/deg", {h.name: (round(h.worst_mm, 2), round(h.worst_deg, 2)) for h in (left, right)})
print("least joint room", {k: (round(v[0], 3), v[1]) for k, v in room.items()})
print("arms closest", round(arms[0], 3), "at step", arms[1], arms[2], arms[3], "; lowest arm point above table", round(low[0], 3), "at", low[1])
print("closest to each leg's hanging place", {k: (round(v[0], 3), v[1]) for k, v in legmin.items()})
