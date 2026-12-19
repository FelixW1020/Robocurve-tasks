"""Where in the script the IK error grows. Usage (task folder): python ikwhere.py <mode>"""
import sys, numpy as np
sys.path.insert(0, ".")
from yam_arena import station, task_file
import demo as D
T = task_file.load("task.py").module
left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
def sync():
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    D.ROT["left"], D.ROT["right"] = left.rot.copy(), right.rot.copy()
sync(); step = 0; last = {"left": 0.5, "right": 0.5}; c = T.blank_pos()
for _ in D.script(T, left, right, sys.argv[1], idle_s=5):
    step += 1; sync()
    for h in (left, right):
        if h.worst_mm > last[h.name] + 0.5:
            last[h.name] = h.worst_mm
            print(step, h.name, round(h.worst_mm, 1), round(h.worst_deg, 1), [round(1000 * float(v)) for v in h.pos + D.TIP * h.rot[:, 2] - c + [-T.K.XF, 0, 0]], np.round(h.rot[:, 2], 2))
