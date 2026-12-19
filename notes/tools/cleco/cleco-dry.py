"""Offline dry run of the fastener demo's arm plan: per phase, the worst IK error and the least joint room of the right arm.

    CLECO_LOT=A python cleco-dry.py [mode]
"""
import sys
import numpy as np
TASK = "/Users/felixwang1020/wt-cleco/tasks/pin-two-drilled-sheets-with-cleco-fasteners"
sys.path.insert(0, TASK)
from yam_arena import ik, station, task_file
mode = sys.argv[1] if len(sys.argv) > 1 else "full"
T = task_file.load(TASK + "/task.py").module
import demo as D
left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
stats, step, qprev = {}, 0, right.q.copy()
for _ in D.script(T, left, right, mode, idle_s=2):
    step += 1
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    D.TOOLROT["left"], D.TOOLROT["right"] = left.rot.copy(), right.rot.copy()
    s = stats.setdefault(D.PHASE["name"], {"first": step, "last": step, "room": 9.0, "jump": 0.0, "ik": 0.0, "zmin": 9.0, "zmax": 0.0})
    s["last"] = step
    s["room"] = min(s["room"], float(np.minimum(right.q - ik.LOWER, ik.UPPER - right.q).min()))
    s["jump"] = max(s["jump"], float(np.abs(right.q - qprev).max())); qprev = right.q.copy()
    s["ik"] = right.worst_mm
    s["zmin"], s["zmax"] = min(s["zmin"], right.pos[2] - T.TOP), max(s["zmax"], right.pos[2] - T.TOP)
print(f"lot {T.LOT} mode {mode} steps {step} worst ik {right.worst_mm:.2f} mm {right.worst_deg:.2f} deg")
for ph, s in stats.items():
    print(f"{ph:7s} {s['first']:5d}-{s['last']:5d} room {s['room']:.2f} jump {s['jump']:.3f} ik so far {s['ik']:.2f} mm  tool z {100*s['zmin']:.1f}..{100*s['zmax']:.1f} cm")
