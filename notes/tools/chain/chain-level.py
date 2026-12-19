"""How well conditioned is the left hand, level and pointing at the door, at the holder and at the keyhole?  Joint
room, IK error for small offsets, and the arm's reach used (distance from the shoulder to the wrist over the arm's
full length), on both layouts."""
import math, os, sys
import numpy as np
TASK = "/Users/felixwang1020/wt-chain/tasks/fasten-and-release-a-door-security-chain"
sys.path.insert(0, TASK); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from yam_arena import task_file
T = task_file.load(TASK + "/task.py").module
import demo as D
K = T.K
for name, at in (("holder", D.hole(T, down=K.PARK_DROP)), ("hole", D.hole(T)), ("keyhole", D.seat(T, 0.0)), ("slot end", D.seat(T, K.U_SLOT - K.NECK_D / 2))):
    p = D.pinch_tool(at) - [0, 0, T.TOP]
    for arm, cl in (("left", -1), ("left", 1), ("right", -1), ("right", 1)):
        R = F.frame((1, 0, 0), (0, cl, 0))
        r = F.reach(arm, p, R)
        if not F.ok(r, 0.0):
            print(f"{T.LOT} {name:8s} {arm} close {cl:+d}: no solution"); continue
        q = r[3]
        # condition: singular values of the position Jacobian
        pp, RR, axes, origins = F.fk(q, F.BASES[arm])
        J = np.array([np.cross(axes[i], pp - origins[i]) for i in range(6)]).T
        sv = np.linalg.svd(J, compute_uv=False)
        worst = 0.0
        for dx in (-0.005, 0.005):
            for ax in range(3):
                pp2 = np.array(p, float); pp2[ax] += dx
                r2 = F.reach(arm, pp2, R, seeds=[q])
                worst = max(worst, r2[0] if r2[2] > 0.01 else 99.0)
        print(f"{T.LOT} {name:8s} {arm} close {cl:+d}: room {r[2]:.2f} smallest singular value {sv[-1]:.3f} worst error for 5 mm offsets {worst:.2f} mm  q {np.round(q, 2)}")
