"""Dry run of the door-chain demo on the Mac: the whole plan with ideal tracking. Per phase: worst IK error, least
joint room of each arm, largest joint jump per step, least distance between the two arms (real collision meshes),
lowest arm point above the table, and least distance from each arm's points to the shut door's board, plate and posts
(arm points behind the door's face plane count as negative).

    CHAIN_LOT=A python chain-dry.py [mode]
"""
import math, os, sys
import numpy as np
TASK = "/Users/felixwang1020/wt-chain/tasks/fasten-and-release-a-door-security-chain"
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
stats, step = {}, 0
qprev = {"left": left.q.copy(), "right": right.q.copy()}
XF = float(T.FRAME_POS[0])
Y0, Y1 = float(T.FRAME_POS[1]) - K.POST_W, float(T.FRAME_POS[1]) + K.HINGE_Y + 0.002 + K.HPOST_W
JUMPS = []
for _ in D.script(T, left, right, mode, idle_s=2):
    step += 1
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    D.TOOLROT["left"], D.TOOLROT["right"] = left.rot.copy(), right.rot.copy()
    ph = D.PHASE["name"]
    s = stats.setdefault(ph, {"first": step, "last": step, "roomL": 9.0, "roomR": 9.0, "arms": (9.0, "", "", 0), "low": (9.0, "", 0),
                              "face": (9.0, "", 0), "jump": 0.0})
    s["last"] = step
    s["roomL"] = min(s["roomL"], float(np.minimum(left.q - ik.LOWER, ik.UPPER - left.q).min()))
    s["roomR"] = min(s["roomR"], float(np.minimum(right.q - ik.LOWER, ik.UPPER - right.q).min()))
    for h in (left, right):
        dq = np.abs(h.q - qprev[h.name])
        if dq.max() > 0.08:
            JUMPS.append((step, ph, h.name, int(dq.argmax()) + 1, round(float(dq.max()), 3)))
        s["jump"] = max(s["jump"], float(dq.max())); qprev[h.name] = h.q.copy()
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
        if ph not in ("pull", "push"):
            # only points level with the door section and its posts count (the arms may pass over it)
            m = (pts[:, 2] < T.TOP + K.DH + 0.010) & (pts[:, 1] > Y0 - 0.005) & (pts[:, 1] < Y1 + 0.005)
            if m.any():
                f = float((XF - pts[m, 0]).min())        # distance in front of the door's face plane
                if f < s["face"][0]:
                    s["face"] = (f, nm, step)
    for h, key in ((left, "jl"), (right, "jr")):
        pass
print(f"lot {T.LOT} mode {mode} steps {step} worst ik L {left.worst_mm:.2f} mm {left.worst_deg:.2f} deg  R {right.worst_mm:.2f} mm {right.worst_deg:.2f} deg")
for ph, s in stats.items():
    print(f"{ph:10s} {s['first']:5d}-{s['last']:5d} roomL {s['roomL']:.2f} roomR {s['roomR']:.2f} jump {s['jump']:.3f} "
          f"arms {1000*s['arms'][0]:.0f} mm ({s['arms'][1]}/{s['arms'][2]} @{s['arms'][3]}) low {1000*s['low'][0]:.0f} mm ({s['low'][1]} @{s['low'][2]}) "
          f"face {1000*s['face'][0]:.1f} mm ({s['face'][1]} @{s['face'][2]})")

print("jumps over 0.08 rad in a step:", JUMPS[:12])
