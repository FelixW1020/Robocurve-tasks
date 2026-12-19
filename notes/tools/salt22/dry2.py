import sys, numpy as np
TASK = "/Users/felixwang1020/wt-salt22/tasks/salt-an-icy-walkway-with-a-hand-scoop"
sys.path.insert(0, TASK)
from yam_arena import ik, station, task_file
T = task_file.load(TASK + "/task.py").module
import demo as D
left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
step = 0; prev = {"left": left.q.copy(), "right": right.q.copy()}
print("limits lo", np.round(ik.LOWER, 2), "hi", np.round(ik.UPPER, 2))
for _ in D.script(T, left, right, "full", idle_s=2):
    step += 1
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    D.TOOLROT["left"], D.TOOLROT["right"] = left.rot.copy(), right.rot.copy()
    for h in (left, right):
        room = np.minimum(h.q - ik.LOWER, ik.UPPER - h.q); j = float(np.abs(h.q - prev[h.name]).max())
        if step % 40 == 0 or j > 0.08:
            print(step, D.PHASE["name"][:22], h.name, "q", np.round(h.q, 2), "room", round(float(room.min()), 2), "j", int(room.argmin()), "jump", round(j, 3))
        prev[h.name] = h.q.copy()
