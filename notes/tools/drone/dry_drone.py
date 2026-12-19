"""Dry run of the drone demo on the Mac: the whole plan with ideal tracking, the drone carried rigidly where the
script expects it. Per phase: worst IK error, least joint room of each arm, largest joint step, least distance between
the two arms (real collision meshes), least distance from each arm to the drone (fingers of a holding hand left out),
the drone's lowest point. The task's own turn counter is fed the drone's pose, so the score is checked too.

    DRONE_LOT=A python dry_drone.py [mode]
"""
import math, os, sys
import numpy as np
TASK = "/Users/felixwang1020/wt-drone/tasks/calibrate-a-drones-compass-by-turning-it"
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
stats, order = {}, []
step = 0
qprev = {"left": left.q.copy(), "right": right.q.copy()}
turns = T.Turns()
prev_pos = None
events = []
was_hold = {"left": None, "right": None}
def _run():
    gen = D.script(T, left, right, mode, idle_s=2)
    while True:
        try:
            next(gen)
        except StopIteration:
            return
        except RuntimeError as err:
            print("PLAN FAILED:", err)
            return
        yield


for _ in _run():
    step += 1
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    D.TOOLROT["left"], D.TOOLROT["right"] = left.rot.copy(), right.rot.copy()
    ph = D.PHASE["name"]
    if ph not in stats:
        order.append(ph)
    s = stats.setdefault(ph, {"first": step, "last": step, "ik": 0.0, "roomL": 9.0, "roomR": 9.0, "arms": (9.0, "", "", 0), "jump": 0.0,
                              "dL": (9.0, "", 0), "dR": (9.0, "", 0), "tL": 9.0, "tR": 9.0, "low": 9.0, "armlow": (9.0, "", 0)})
    s["last"] = step
    for h, key in ((left, "roomL"), (right, "roomR")):
        rm = np.minimum(h.q - ik.LOWER, ik.UPPER - h.q)
        if float(rm.min()) < s[key]:
            s[key] = float(rm.min()); s[key + "_at"] = (int(rm.argmin()) + 1, step)
    for h in (left, right):
        s["jump"] = max(s["jump"], float(np.abs(h.q - qprev[h.name]).max())); qprev[h.name] = h.q.copy()
    s["ik"] = max(s["ik"], left.worst_mm, right.worst_mm)
    left.worst_mm = right.worst_mm = 0.0
    est = D.EST["est"]
    pos, rot = est.pos.copy(), est.rot()
    quat = K._quat(rot)
    # grasp consistency: a hand that has just closed must be where its grasp says
    for h, sag in ((left, D.SAGS["left"]), (right, D.SAGS["right"])):
        g = D.HOLD[h.name]
        if g is not None and was_hold[h.name] is None:
            tp, tr = est.tool(g)
            events.append((step, ph, h.name, "takes", round(1000 * float(np.linalg.norm(tp - sag.want)), 2),
                           round(math.degrees(float(np.linalg.norm(D._rotvec(tr @ sag.want_rot.T)))), 2)))
        if g is None and was_hold[h.name] is not None:
            events.append((step, ph, h.name, "lets go", 0, 0))
        was_hold[h.name] = g
    low = K.lowest(pos, quat) - T.TOP
    holders = [n for n in ("left", "right") if D.HOLD[n] is not None]
    speed = 0.0 if prev_pos is None else float(np.linalg.norm(pos - prev_pos)) * D.CONTROL_HZ
    prev_pos = pos.copy()
    if holders or low < T.AIR:
        turns.step(low, speed, K.attitude(quat))
    if holders:
        s["low"] = min(s["low"], low)
    if step % 3:
        continue
    pl, pr = A.arm_points("left", left.q, left.grip), A.arm_points("right", right.q, right.grip)
    d = A.closest(pl, pr)
    if d[0] < s["arms"][0]:
        s["arms"] = (d[0], d[1], d[2], step)
    for nm, pts, key, tk in (("left", pl, "dL", "tL"), ("right", pr, "dR", "tR")):
        for ln, p in pts.items():
            lo = float(p[:, 2].min() - T.TOP)
            if lo < s["armlow"][0]:
                s["armlow"] = (lo, nm[0].upper() + " " + ln, step)
            dd = K.drone_distance(p, pos, quat)
            if ln.startswith("tip"):
                s[tk] = min(s[tk], dd)
            elif dd < s[key][0]:
                s[key] = (dd, ln, step)
print("plan:", D.PLAN)
print(f"{'phase':18s} {'steps':>11s} {'ik mm':>6s} {'roomL':>6s} {'roomR':>6s} {'jump':>5s} {'arms mm':>22s} {'L-drone mm':>18s} {'Ltip':>5s} {'R-drone mm':>18s} {'Rtip':>5s} {'low mm':>7s} {'arm low':>16s}")
for ph in order:
    s = stats[ph]
    print(f"{ph:18s} {s['first']:5d}-{s['last']:5d} {s['ik']:6.2f} {s['roomL']:6.2f} {s['roomR']:6.2f} {s['jump']:5.2f} "
          f"{1000 * s['arms'][0]:6.0f} {s['arms'][1][:6]:>6s}/{s['arms'][2][:6]:<6s}@{s['arms'][3]:<4d}{1000 * s['dL'][0]:6.0f} {s['dL'][1][:8]:>8s}@{s['dL'][2]:<4d} {1000 * s['tL']:5.0f} "
          f"{1000 * s['dR'][0]:6.0f} {s['dR'][1][:8]:>8s}@{s['dR'][2]:<4d} {1000 * s['tR']:5.0f} {1000 * s['low'] if s['low'] < 9 else -1:7.0f} {1000 * s['armlow'][0]:5.0f} {s['armlow'][1]:>9s}")
for ph in order:
    s = stats[ph]
    print("   least joint room: %-18s L joint %s  R joint %s" % (ph, s.get("roomL_at"), s.get("roomR_at")))
for e in events:
    print("  step %5d %-16s %-5s %-7s off %.2f mm %.2f deg" % e)
est = D.EST["est"]
quat = K._quat(est.rot())
att = K.attitude(quat)
low = K.lowest(est.pos, quat) - T.TOP
feet = [K.place(est.pos, quat, f)[:2] for f in K.FEET]
stands, pad = T.standing(low, att["up_tilt"], 0.0, 0.0), T.on_pad(feet)
print("steps", step, "level bins", len(turns.level), "plumb bins", len(turns.plumb), "level_done", turns.level_done, "both_done", turns.both_done,
      "dropped", turns.dropped, "stands", stands, "on pad", pad, "low mm %.1f" % (1000 * low),
      "score", T.score_from(turns.level_done, turns.both_done, turns.dropped, stands, pad, True))
