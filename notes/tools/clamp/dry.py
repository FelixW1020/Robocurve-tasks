"""Dry run of the clamp demo on the Mac: plays the script with ideal hands (the tool point is where it is commanded),
and reports reach, the two arms' clearance from each other and from the fixed outlet, and the step count.

    PYTHONPATH=<yam_arena copy> uv run --python 3.12 --with numpy python dry.py <task folder> [lot] [mode]
"""
import importlib, os, sys
import numpy as np
task_dir, lot, mode = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "A"), (sys.argv[3] if len(sys.argv) > 3 else "full")
sys.path.insert(0, task_dir)
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
os.environ["CLAMP_LOT"] = lot
import armgeo as A
import fastik as F
import demo as D
import task as T
from yam_arena import station
K = T.K
left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
op, oq = T.outlet_pose()
fixed = K.piece_points(K.outlet_pieces(T.FACE, T.POST)) + op
gen = D.script(T, left, right, mode)
bad = {}
steps, worst, marks, low = 0, (9.0, 0, "", ""), [], (9.0, 0)
near_out = {"left": (9.0, 0), "right": (9.0, 0)}
HAND = ("link4", "link5", "gripper", "tip_left", "tip_right")
try:
    for _ in gen:
        steps += 1
        D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
        D.TOOLR["left"], D.TOOLR["right"] = left.rot.copy(), right.rot.copy()
        if steps % 4 == 0:
            pl, pr = A.arm_points("left", left.q, left.grip), A.arm_points("right", right.q, right.grip)
            d = A.closest(pl, pr)
            if d[0] < worst[0]:
                worst = (d[0], steps, d[1], d[2])
            for name, pts in (("left", pl), ("right", pr)):
                allp = np.vstack([pts[n] for n in HAND])
                z = float(allp[:, 2].min()) - T.TOP
                if z < low[0]:
                    low = (z, steps, name)
                dd = float(np.sqrt(((allp[::3, None, :] - fixed[None, ::2, :]) ** 2).sum(-1)).min())
                if dd < near_out[name][0]:
                    near_out[name] = (dd, steps)
        for h in (left, right):
            if h.worst_mm > 1.0 and not bad.get(h.name):
                bad[h.name] = (steps, np.round(h.pos - [0, 0, T.TOP], 3), np.round(h.rot[:, 2], 2), np.round(h.rot[:, 0], 2))
        if steps % 100 == 0:
            marks.append((steps, np.round(left.pos - [0, 0, T.TOP], 3), np.round(right.pos - [0, 0, T.TOP], 3)))
except RuntimeError as err:
    print("STOPPED:", err, "at step", steps)
print(f"lot {lot} mode {mode}: {steps} steps ({steps / 20:.0f} s)")
print(f"worst IK: left {left.worst_mm:.2f} mm {left.worst_deg:.2f} deg, right {right.worst_mm:.2f} mm {right.worst_deg:.2f} deg")
print(f"arms nearest each other: {1000 * worst[0]:.0f} mm at step {worst[1]} ({worst[2]} - {worst[3]})")
print(f"lowest hand point: {1000 * low[0]:.0f} mm above the table at step {low[1]} ({low[2] if len(low) > 2 else ''})")
print("nearest to the outlet's corner points:", {k: f"{1000 * v[0]:.0f} mm at step {v[1]}" for k, v in near_out.items()})
print("first step with IK error over 1 mm:", bad)
for m in marks[::2]:
    print("  step", m[0], "L", m[1], "R", m[2])
