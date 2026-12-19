"""Lift trajectory feasibility: opposite arm holds the shank from the front; hand pitch follows the leg by a factor k."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from yam_arena import ik
from yam_arena.constants import READY
from gate1 import frame, ZK
from gate2 import best, seeds

def traj(arm, xk, yk, RG, a0, k, top=50):
    out, q, ok = [], None, True
    for deg in range(0, top + 1, 5):
        th = math.radians(deg)
        p = np.array([xk - RG * math.sin(th), yk, ZK - RG * math.cos(th)])
        a = math.radians(a0 - k * deg)
        R = frame((math.sin(a), 0, -math.cos(a)), (0, -1, 0))
        ss = ([q] if q is not None else []) + seeds
        q, pe, re = best(arm, p, R, ss)
        room = float(np.minimum(q - ik.LOWER, ik.UPPER - q).min())
        out.append((deg, pe, re, room))
        ok &= pe < 3 and re < 2
    return ok, out

for arm, yk in (("right", 0.11), ("right", -0.11)):
    for xk in (0.40, 0.44, 0.48):
        for RG in (0.24, 0.28):
            for a0 in (75, 60):
                for k in (0.0, 0.5, 1.0):
                    ok, out = traj(arm, xk, yk, RG, a0, k)
                    worst = max(out, key=lambda r: r[1] + 3 * r[2])
                    print(f"{arm} leg y{yk:+.2f} xk {xk} RG {RG} a0 {a0} k {k}: {'OK ' if ok else 'no '} min room {min(r[3] for r in out):.2f}; worst at {worst[0]} deg: {worst[1]:.0f} mm {worst[2]:.0f} deg")
