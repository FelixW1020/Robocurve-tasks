"""Dry run of the mint-box demo on the Mac: the whole plan with ideal tracking. Per phase: worst IK error, least joint
room of each arm, least distance between the two arms (real collision meshes), lowest arm point above the table, least
distance from the right arm to the box (lying, or carried rigidly by the left hand), and the box's lowest point over
the dish while it is carried.

    MINT_LOT=A python dry_mint.py [mode]
"""
import math, os, sys
import numpy as np
TASK = "/Users/felixwang1020/wt-mint/tasks/shake-two-mints-out-of-a-flip-top-box"
T_ = "/Users/felixwang1020/benchmark-tasks/notes/tools"
for p in (TASK, T_, T_ + "/clog"):
    sys.path.insert(0, p)
import armgeo as A
from yam_arena import ik, station, task_file

mode = sys.argv[1] if len(sys.argv) > 1 else "full"
T = task_file.load(TASK + "/task.py").module
K = T.K
import demo as D
left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
A.PTS = {n: v[::2] for n, v in A.PTS.items()}
top = np.array([0.0, 0.0, T.TOP])
bpos, bquat = T.box_start()
corners = np.array([[sx * K.W / 2, sy * K.T / 2, sz * K.H / 2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
grasp = None
stats = {}
step = 0
qprev = {"left": left.q.copy(), "right": right.q.copy()}
for _ in D.script(T, left, right, mode, idle_s=2):
    step += 1
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    D.TOOLROT["left"], D.TOOLROT["right"] = left.rot.copy(), right.rot.copy()
    ph = D.PHASE["name"]
    s = stats.setdefault(ph, {"first": step, "last": step, "ik": 0.0, "roomL": 9.0, "roomR": 9.0, "arms": (9.0, "", "", 0), "low": (9.0, "", 0),
                              "rbox": (9.0, "", 0), "boxlow": 9.0, "jump": 0.0})
    s["last"] = step
    s["roomL"] = min(s["roomL"], float(np.minimum(left.q - ik.LOWER, ik.UPPER - left.q).min()))
    s["roomR"] = min(s["roomR"], float(np.minimum(right.q - ik.LOWER, ik.UPPER - right.q).min()))
    for h in (left, right):
        s["jump"] = max(s["jump"], float(np.abs(h.q - qprev[h.name]).max())); qprev[h.name] = h.q.copy()
    s["ik"] = max(left.worst_mm, right.worst_mm)
    closed = left.grip * D.FULL_OPEN < K.W + 0.002
    if closed and grasp is None:
        grasp = (left.rot.T @ K._rotation(bquat), left.rot.T @ (bpos - left.pos))
    if not closed and grasp is not None:
        grasp = None
    if grasp is not None:
        bpos, bquat = left.pos + left.rot @ grasp[1], K._quat(left.rot @ grasp[0])
    if step % 3:
        continue
    pl, pr = A.arm_points("left", left.q, left.grip), A.arm_points("right", right.q, right.grip)
    d = A.closest(pl, pr)
    if d[0] < s["arms"][0]:
        s["arms"] = (d[0], d[1], d[2], step)
    for nm, pts in (*[("L " + k, v) for k, v in pl.items()], *[("R " + k, v) for k, v in pr.items()]):
        lo = float(pts[:, 2].min() - T.TOP)
        if lo < s["low"][0]:
            s["low"] = (lo, nm, step)
    Rb = K._rotation(bquat)
    for nm, pts in pr.items():
        dd = float(K._obb(pts, np.asarray(bpos), Rb, (K.W, K.T, K.H)).min())
        if dd < s["rbox"][0]:
            s["rbox"] = (dd, nm, step)
    cw = corners @ Rb.T + bpos
    if grasp is not None and any(K.over_dish(c, T.DISH_XY) for c in cw):
        s["boxlow"] = min(s["boxlow"], float(cw[:, 2].min() - T.TOP - K.DISH_H))
print(f"lot {T.LOT} mode {mode} steps {step} worst ik L {left.worst_mm:.2f} mm {left.worst_deg:.2f} deg  R {right.worst_mm:.2f} mm {right.worst_deg:.2f} deg")
for ph, s in stats.items():
    print(f"{ph:6s} {s['first']:5d}-{s['last']:5d} roomL {s['roomL']:.2f} roomR {s['roomR']:.2f} jump {s['jump']:.3f} "
          f"arms {1000*s['arms'][0]:.0f} mm ({s['arms'][1]}/{s['arms'][2]} @{s['arms'][3]}) low {1000*s['low'][0]:.0f} mm ({s['low'][1]} @{s['low'][2]}) "
          f"R-box {1000*s['rbox'][0]:.1f} mm ({s['rbox'][1]} @{s['rbox'][2]}) box over rim {1000*s['boxlow']:.0f} mm")
