"""Dry run of the salting demo on the Mac: the whole plan with ideal tracking. Per phase: worst IK error and least
joint room of each arm, and the least distance between the two tool points.
    SALT_LOT=A python dry_salt.py [mode]"""
import sys, numpy as np
TASK = "/Users/felixwang1020/wt-salt22/tasks/salt-an-icy-walkway-with-a-hand-scoop"
sys.path.insert(0, TASK)
from yam_arena import ik, station, task_file
mode = sys.argv[1] if len(sys.argv) > 1 else "full"
T = task_file.load(TASK + "/task.py").module
import demo as D
left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
stats, step = {}, 0
prev = {"left": left.q.copy(), "right": right.q.copy()}
for _ in D.script(T, left, right, mode, idle_s=2):
    step += 1
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    D.TOOLROT["left"], D.TOOLROT["right"] = left.rot.copy(), right.rot.copy()
    ph = D.PHASE["name"].split(" M")[0].split(" P")[0].split(" A")[0].split(" W")[0]
    s = stats.setdefault(ph, {"first": step, "last": step, "mm": 0.0, "roomL": 9.0, "roomR": 9.0, "apart": 9.0, "jump": 0.0, "low": 9.0})
    s["last"] = step
    for h, key in ((left, "roomL"), (right, "roomR")):
        s[key] = min(s[key], float(np.minimum(h.q - ik.LOWER, ik.UPPER - h.q).min()))
        p, _ = ik.tcp_pose(h.q, h.base)
        s["mm"] = max(s["mm"], 1000 * float(np.linalg.norm(p - h.pos)))
        s["jump"] = max(s["jump"], float(np.abs(h.q - prev[h.name]).max()))
        prev[h.name] = h.q.copy()
        s["low"] = min(s["low"], float(p[2] - T.TOP))
    s["apart"] = min(s["apart"], float(np.linalg.norm(left.pos - right.pos)))
print("lot", T.LOT, "mode", mode, "steps", step, "worst ik", round(left.worst_mm, 2), round(right.worst_mm, 2), "mm")
for ph, s in stats.items():
    print(f"  {ph:22s} steps {s['first']:5d}-{s['last']:5d} ik {s['mm']:6.2f} mm roomL {s['roomL']:.2f} roomR {s['roomR']:.2f} apart {s['apart']:.2f} jump {s['jump']:.3f} low {s['low']:.3f}")
