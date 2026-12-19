import sys, math
import numpy as np
from g4 import F, A, D, UP, sols
sys.path.insert(0, "/Users/felixwang1020/wt-clamp/tasks/reassemble-a-sanitary-tri-clamp-joint")
import task as T
import demo as DM
K = T.K
p = DM.plan(T)
t = math.acos(1.0 - DM.HOLD_X / K.ELBOW_R); tangent = np.array([math.sin(t), 0.0, -math.cos(t)])
top = np.array([0, 0, T.TOP]); joint = p["joint"]
for tilt in (0.0, 5.0, 10.0, 15.0, 20.0, -10.0):
    rot = DM.axis_turn(tangent, -tilt) @ DM.level((0.0, -1.0, 0.0), p["elbow_roll"])
    a = rot[:, 2]
    row = []
    for name, pos in (("take", p["elbow"]["take"]), ("lead", p["elbow"]["take"] - 0.1 * a), ("lead60", p["elbow"]["take"] - 0.06 * a), ("seat", p["elbow"]["seat"]), ("under", p["elbow"]["seat"] - 0.02 * UP)):
        qs = sols("left", pos - top, rot, n=1)
        if qs:
            pts = A.arm_points("left", qs[0], 0.4)
            hi = max(float(pts[n][:, 2].max()) for n in ("link4", "link5", "gripper")) - joint[2]
            lo = min(float(pts[n][:, 2].min()) for n in ("link4", "link5", "gripper", "tip_left", "tip_right")) - T.TOP
            row.append(f"{name}: ok (top {1000*hi:+.0f} mm from the clamp's plane, lowest {1000*lo:.0f} above table)")
        else:
            row.append(f"{name}: OUT")
    print(f"tilt {tilt:+.0f}: approach {np.round(a, 2)} | " + "; ".join(row))
