"""Play the task's demo plan through the stock kinematics: worst IK error per arm and where; arm-to-arm clearance.
    PYTHONPATH=<yampkg> python dry.py <task folder>"""
import sys, pathlib
import numpy as np
task = pathlib.Path(sys.argv[1]).resolve(); sys.path.insert(0, str(task))
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import task as T  # noqa
from yam_arena import demo as D, ik
from yam_arena.constants import LEFT_BASE_POS, RIGHT_BASE_POS, ARM_JOINTS
import armgeo as G
wps = T.demo()
plans = {a: D.ArmPlan(w, LEFT_BASE_POS if a == "left" else RIGHT_BASE_POS) for a, w in wps.items()}
dur = max(p.duration for p in plans.values()); print("duration", round(dur, 1), "s =", int(dur * 20), "steps", {a: round(p.duration, 1) for a, p in plans.items()})
worst = {a: (0, "") for a in plans}; close = (9, "")
t = 0.0; lastlab = {}
while t < dur + 0.05:
    q = {}
    for a, p in plans.items():
        before = p.worst_ik_mm, p.worst_ik_deg
        act, lab = p.action7(min(t, p.duration)); q[a] = act[:6]
        if lab != lastlab.get(a):
            pos, rot, f, _ = p.target(min(t, p.duration)); room = float(np.min(np.minimum(act[:6] - ik.LOWER, ik.UPPER - act[:6])))
            print(f"  t {t:5.1f} {a:5s} {lab:42s} tcp {np.round(pos - np.array([0, 0, T.TOP]), 3)} room {room:5.2f} worst so far {p.worst_ik_mm:.1f} mm {p.worst_ik_deg:.1f} deg")
            lastlab[a] = lab
    if len(q) == 2:
        c = G.closest(G.arm_points("left", q["left"], 0.1), G.arm_points("right", q["right"], 0.1))
        if c[0] < close[0]: close = (c[0], f"t {t:.1f} {c[1:]}")
    t += 0.05
for a, p in plans.items(): print(a, "worst IK", round(p.worst_ik_mm, 2), "mm", round(p.worst_ik_deg, 2), "deg")
print("closest arm-to-arm", round(close[0] * 1000), "mm", close[1])
