"""Play the door demo's script without the simulator: IK error, joint room, arm-to-arm clearance, lowest arm point,
and the arms' clearance from the fixture's solid pieces (the handle and keeper are not modelled here)."""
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
D.ROT["left"], D.ROT["right"] = left.rot.copy(), right.rot.copy()
rng = np.random.default_rng(2)
fix = np.vstack([K.place(T.door_pos(), (0, 0, 0, 1), rng.dirichlet(np.ones(len(p[0])) * 0.5, 150) @ p[0]) for p in K.door_pieces() if p[2]])
room = {"left": (9.0, 0), "right": (9.0, 0)}
arms = (9.0, 0, None, None); low = (9.0, 0); step = 0
fmin = {"left": (9.0, 0, ""), "right": (9.0, 0, "")}
for _ in D.script(T, left, right, mode, idle_s=5):
    step += 1
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    D.ROT["left"], D.ROT["right"] = left.rot.copy(), right.rot.copy()
    for h in (left, right):
        r = float(np.minimum(h.q - ik.LOWER, ik.UPPER - h.q).min())
        if r < room[h.name][0]:
            room[h.name] = (r, step)
    if step % 4 == 0:
        a, b = A.arm_points("left", left.q, left.grip), A.arm_points("right", right.q, right.grip)
        d = A.closest(a, b)
        if d[0] < arms[0]:
            arms = (d[0], step, d[1], d[2])
        for nm, pts in (("left", a), ("right", b)):
            for link, p in pts.items():
                z = float(p[:, 2].min()) - T.TOP
                if z < low[0]:
                    low = (z, step, nm, link)
                dd = float(np.sqrt(((p[::3, None] - fix[None, ::2]) ** 2).sum(-1)).min())
                if dd < fmin[nm][0]:
                    fmin[nm] = (dd, step, link)
print("mode", mode, "lot", T.LOT, "steps", step, "worst IK mm/deg", {h.name: (round(h.worst_mm, 2), round(h.worst_deg, 2)) for h in (left, right)})
print("  least joint room", {k: (round(v[0], 3), v[1]) for k, v in room.items()})
print("  arms closest", round(arms[0], 3), "at step", arms[1], arms[2], arms[3], "; lowest arm point above table", round(low[0], 3), "at", low[1:])
print("  closest to the fixture", {k: (round(v[0], 3), v[1], v[2]) for k, v in fmin.items()})
