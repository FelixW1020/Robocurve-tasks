"""Play the demo's script offline: IK error, joint room, arm-arm and arm-head gaps at every step."""
import os, sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
sys.path.insert(0, ".")
mode = sys.argv[1] if len(sys.argv) > 1 else "probe"
from yam_arena import task_file, station, ik
import demo as D, fastik as F, armgeo as G
T = task_file.load("task.py").module
import helmkit as K
left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
gen = D.script(T, left, right, mode)
HEADW = K.head_points() + T.head_pos()
_pp = T.post_pos()
POSTW = np.array([[_pp[0] + sx * K.POST[0] / 2, _pp[1] + sy * K.POST[1] / 2, _pp[2] + z] for sx in (-1, -0.5, 0, 0.5, 1) for sy in (-1, -0.5, 0, 0.5, 1) for z in np.linspace(0, K.POST[2], 8)])
HP = K.helmet_points()
PLACED = {"done": False}
step = 0; worst = {"ik": 0, "arm": 9, "headL": 9, "headR": 9, "room": 9, "low": 9}
rows = []; OBS = []
while True:
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    D.ROT["left"], D.ROT["right"] = left.rot.copy(), right.rot.copy()
    try: next(gen)
    except StopIteration: break
    step += 1
    if step % 4: continue
    a = G.arm_points("left", left.q, left.grip); b = G.arm_points("right", right.q, right.grip)
    d = G.closest(a, b)[0]
    gh = [min(np.sqrt(((p[:, None] - HEADW[None]) ** 2).sum(-1)).min() for p in pts.values()) for pts in (a, b)]
    low = min(min(p[:, 2].min() for p in pts.values()) for pts in (a, b)) - T.TOP
    room = min(float(np.minimum(h.q - F.LOWER, F.UPPER - h.q).min()) for h in (left, right))
    hangf = K.hang_frame(); Gm = hangf.T @ D.take_rot(); far = 0.0
    for h, side, kind, hold in ((left, 1.0, 'socket', np.array([-D.SOCKET_UP, 0, 0])), (right, -1.0, 'plug', np.array([-D.PLUG_UP, 0, 0]))):
        if h.grip < 0.2:
            Rh = h.rot @ Gm.T
            end = h.pos - Rh @ hold + Rh @ K.strap_end(kind)
            anchor = K.seated_pose(T.head_pos())[0] + K.divider(side)
            far = max(far, float(np.linalg.norm(end - anchor)))
    worst['strap'] = max(worst.get('strap', 0), far)
    hgap = 9.0
    if not D.CARRY.get('on'):
        if 'on' in D.CARRY: PLACED['done'] = True
        hpos = K.seated_pose(T.head_pos())[0] if PLACED['done'] else T.helmet_start()[0]
        hw = HP + hpos
        obs = np.vstack([hw, POSTW])
        og = [min(np.sqrt(((p[:, None] - obs[None]) ** 2).sum(-1)).min() for p in pts.values()) for pts in (a, b)]
        worst['obsL'] = min(worst.get('obsL', 9), og[0]); worst['obsR'] = min(worst.get('obsR', 9), og[1])
        OBS.append((step, og[0], og[1]))
    if D.CARRY.get('on'):
        gg, RR = D.rim_hold(K)
        Rhel = right.rot @ RR.T
        hp_ = right.pos - Rhel @ gg
        hpts = K.helmet_points() @ Rhel.T + hp_
        hgap = min(np.sqrt(((np.vstack(list(a.values()))[:, None] - hpts[None]) ** 2).sum(-1)).min(), np.sqrt(((HEADW[:, None] - hpts[None]) ** 2).sum(-1)).min())
        worst['helmet'] = min(worst.get('helmet', 9), hgap)
    rows.append((step, d, gh[0], gh[1], low, room, far, hgap))
    worst["arm"] = min(worst["arm"], d); worst["headL"] = min(worst["headL"], gh[0]); worst["headR"] = min(worst["headR"], gh[1])
    worst["room"] = min(worst["room"], room); worst["low"] = min(worst["low"], low)
print("steps", step, "worst ik mm", round(max(left.worst_mm, right.worst_mm), 2), "deg", round(max(left.worst_deg, right.worst_deg), 2))
print({k: round(1000 * v, 1) if k != "room" else round(v, 2) for k, v in worst.items() if k != "ik"})
for r in rows[::10]: print("step %4d arm-arm %5.0f headL %5.0f headR %5.0f lowest %5.0f mm room %.2f strap %.0f mm" % (r[0], 1000*r[1], 1000*r[2], 1000*r[3], 1000*r[4], r[5], 1000*r[6]) + (' helmet gap %.0f' % (1000*r[7]) if r[7] < 9 else ''))

print("gaps to the helmet at rest and the stand (L, R), every 20 steps:")
print(" ".join(f"{s}:{1000*l:.0f}/{1000*r:.0f}" for s, l, r in OBS[::5]))
print("close:", " ".join(f"{s}:{1000*l:.0f}/{1000*r:.0f}" for s, l, r in OBS if min(l, r) < 0.012))
