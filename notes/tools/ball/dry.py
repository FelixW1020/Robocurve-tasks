"""Dry run of the demo without the simulator: the script's own IK, with the arms' collision shapes placed by forward
kinematics. Reports the worst IK error, the least joint room, the least distance between the two arms, the lowest
point of each arm, and the least distance from an arm to a ball it is not holding, to the tray and to the bin.

    BALL_LOT=A python dry.py <task dir> [mode]
"""
import math, os, sys
import numpy as np
task_dir = sys.argv[1]; mode = sys.argv[2] if len(sys.argv) > 2 else "full"
sys.path.insert(0, task_dir)
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as A
from yam_arena import ik, station, task_file
import demo as Dm
T = task_file.load(os.path.join(task_dir, "task.py")).module
K = T.K
left, right = Dm.Hand("left", station.BASES["left"]), Dm.Hand("right", station.BASES["right"])
notes = {}
gen = Dm.script(T, left, right, mode, notes=notes)
p = Dm.plan(T)
# a stand-in for the simulator's balls: where each is, and who holds it
ball = {n: T.ball_start(k).copy() for k, n in enumerate(T.BALLS)}
held = {"left": None, "right": None}
lead_seen = None
worst = {"arms": (9, 0, ""), "room": (9, 0, ""), "low": (9, 0, ""), "ball": (9, 0, ""), "box": (9, 0, ""), "ikmm": 0.0}
A.PTS = {n: v[::4] for n, v in A.PTS.items()}          # thinner clouds: this is a screen, the simulator is the test
phases = {}                                            # phase -> [first step, last step, worst ik mm (L, R), least room, least arms mm]
ik_seen = {"left": 0.0, "right": 0.0}
boxes = [(c + [0, 0, T.TOP], np.array(s) / 2) for _, c, s in K.tray_boxes(T.TRAY_XY, T.TRAY_YAW)] + \
        [(c + [0, 0, T.TOP], np.array(s) / 2) for _, c, s in K.bin_boxes(T.BIN_XY, T.BIN_YAW)] + \
        [(c + [0, 0, T.TOP], np.array(s) / 2) for _, c, s in K.bin_boxes(T.BOX_XY, T.BOX_YAW)]
step = 0
falling = None
log = []
while True:
    prev = {"left": left.grip, "right": right.grip}
    try:
        next(gen)
    except StopIteration:
        break
    step += 1
    Dm.TOOL["left"], Dm.TOOL["right"] = left.pos.copy(), right.pos.copy()
    # crude stand-in for grasping: a hand that closes on a ball within 2 cm of its tool point holds it; opening lets go
    for h in (left, right):
        g = h.grip * Dm.FULL_OPEN
        if held[h.name] is None and g < K.BALL_D - 0.002 and prev[h.name] * Dm.FULL_OPEN >= K.BALL_D - 0.002:
            near = [n for n in T.BALLS if np.linalg.norm(ball[n] - h.pos) < 0.02]
            if near:
                held[h.name] = near[0]
        if held[h.name] is not None and g > K.BALL_D + 0.004:
            n = held[h.name]; held[h.name] = None
            if h is right and np.linalg.norm(h.pos[:2] - p["spot"][:2]) < 0.02 and h.pos[2] > p["spot"][2] + 0.08:
                falling = (n, step)                     # the drop
            elif K.inside(h.pos, T.BIN_XY, 0.0, K.BIN_INNER) or K.inside(h.pos, T.BOX_XY, 0.0, K.BIN_INNER):
                ball[n] = np.array([h.pos[0], h.pos[1], T.TOP + K.BIN_FLOOR + K.BALL_R])
            else:
                ball[n] = np.array([h.pos[0], h.pos[1], T.TOP + K.TRAY_FLOOR + K.BALL_R])
        if held[h.name] is not None:
            ball[held[h.name]] = h.pos.copy()
    if falling is not None:
        n, s0 = falling
        # the left hand's catch: a good ball is at the ring when it closes, a flat one is on the table
        if left.grip * Dm.FULL_OPEN < K.BALL_D - 0.002 and prev["left"] * Dm.FULL_OPEN >= K.BALL_D - 0.002:
            lead_seen = step - s0
            if n in T.GOOD:
                held["left"] = n; ball[n] = left.pos.copy(); Dm.GAPS["left"] = K.BALL_D
            else:
                ball[n] = p["spot"] + K.BALL_R * Dm.UP; Dm.GAPS["left"] = Dm.CATCH
            falling = None
        else:
            ball[n] = p["spot"] + np.array([0, 0, 0.10])
    elif held["left"] is None:
        Dm.GAPS["left"] = left.grip * Dm.FULL_OPEN
    pl, pr = A.arm_points("left", left.q, left.grip), A.arm_points("right", right.q, right.grip)
    d = A.closest(pl, pr)
    ph = phases.setdefault(notes.get("phase", "?") + f" #{sum(1 for k in phases if k.split(' #')[0] == notes.get('phase', '?')) if notes.get('phase', '?') + ' #0' not in phases or list(phases)[-1].split(' #')[0] != notes.get('phase', '?') else 0}" if False else notes.get("phase", "?"), [step, step, 0.0, 0.0, 9.0, 9.0, ""])
    ph[1] = step
    ph[2] = max(ph[2], left.worst_mm - ik_seen["left"] if left.worst_mm > ik_seen["left"] else 0.0)
    ph[3] = max(ph[3], right.worst_mm - ik_seen["right"] if right.worst_mm > ik_seen["right"] else 0.0)
    if left.worst_mm > ik_seen["left"]: ph[2] = left.worst_mm
    if right.worst_mm > ik_seen["right"]: ph[3] = right.worst_mm
    ik_seen["left"], ik_seen["right"] = left.worst_mm, right.worst_mm
    rooms = [float(np.minimum(h.q - ik.LOWER, ik.UPPER - h.q).min()) for h in (left, right)]
    ph[4] = min(ph[4], min(rooms))
    if d[0] < ph[5]: ph[5], ph[6] = d[0], f"{d[1]}-{d[2]} @{step}"
    if d[0] < worst["arms"][0]: worst["arms"] = (d[0], step, f"{d[1]}-{d[2]}")
    for h, pts in ((left, pl), (right, pr)):
        room = float(np.minimum(h.q - ik.LOWER, ik.UPPER - h.q).min())
        if room < worst["room"][0]: worst["room"] = (room, step, h.name)
        allp = np.vstack(list(pts.values()))
        low = float(allp[:, 2].min()) - T.TOP
        if low < worst["low"][0]: worst["low"] = (low, step, h.name)
        for n in T.BALLS:
            if held[h.name] == n or (falling and falling[0] == n) or np.linalg.norm(ball[n] - h.pos) < 0.03:
                continue
            dd = float(np.linalg.norm(allp - ball[n], axis=1).min()) - K.BALL_R
            if dd < worst["ball"][0]: worst["ball"] = (dd, step, f"{h.name}-{n}")
        for c, half in boxes:
            q = np.abs(allp - c) - half
            dd = float(np.linalg.norm(np.maximum(q, 0), axis=1).min())
            inside = (q.max(1) < 0).any()
            dd = -0.001 if inside else dd
            if dd < worst["box"][0]: worst["box"] = (dd, step, h.name)
    if step % 100 == 0:
        log.append((step, dict(held), notes.get("verdict")))
worst["ikmm"] = max(left.worst_mm, right.worst_mm)
print("steps", step, "lead", p["lead"], "lead seen", lead_seen)
print("notes", notes)
for k, v in worst.items():
    print(k, (round(1000 * v[0], 1), v[1], v[2]) if isinstance(v, tuple) and k != "room" else (round(math.degrees(v[0]), 1), v[1], v[2]) if k == "room" else round(v, 2))
print("worst ik deg", round(max(left.worst_deg, right.worst_deg), 2))
for name, (a, b, il, ir, room, arms, what) in phases.items():
    print(f"  {name:32s} steps {a:4d}-{b:4d}  new worst ik L {il:5.1f} R {ir:5.1f} mm  room {math.degrees(room):5.1f} deg  arms {1000*arms:6.1f} mm {what}")
print("balls end:", {n: T.place_of(b) for n, b in ball.items()})
