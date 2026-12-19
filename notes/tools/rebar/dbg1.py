import math, os, sys
import numpy as np
TASK = "/Users/felixwang1020/wt-rebar/tasks/cap-exposed-rebar-stubs"
T_ = "/Users/felixwang1020/benchmark-tasks/notes/tools"
for p in (TASK, T_, T_ + "/clog", T_ + "/shade"):
    sys.path.insert(0, p)
from yam_arena import ik, station, task_file
lot = sys.argv[1]
os.environ["REBAR_LOT"] = lot
T = task_file.load(TASK + "/task.py").module
import demo as D
left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
print("READY tool right", np.round(right.pos - [0, 0, T.TOP], 3), "left", np.round(left.pos - [0, 0, T.TOP], 3))
D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
step = 0; last = None
for _ in D.script(T, left, right, "full", idle_s=2):
    step += 1
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    p, R = ik.tcp_pose(right.q, right.base)
    err = 1000 * np.linalg.norm(p - right.pos)
    room = math.degrees(float(np.minimum(right.q - ik.LOWER, ik.UPPER - right.q).min()))
    j = int(np.argmin(np.minimum(right.q - ik.LOWER, ik.UPPER - right.q)))
    if (err > 1.0 or room < 6.0) and (last is None or step - last > 8):
        last = step
        print(f"step {step}: err {err:.1f} mm room {room:.1f} deg (joint {j+1}) want {np.round(right.pos - [0,0,T.TOP],3)} lean {math.degrees(math.acos(-right.rot[2,2])):.0f} q {np.round(right.q,2)}")
print("limits", np.round(ik.LOWER, 2), np.round(ik.UPPER, 2))
