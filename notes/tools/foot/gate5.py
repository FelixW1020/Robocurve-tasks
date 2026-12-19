"""Cradle hold: a closed hand under the sole, fingers pointing away from the robot, pitched ``a`` (90 level, 100 tips up).
The fingertips' top edge supports the sole ``s`` m ahead of the shank's axis. Opposite arm holds, same-side arm tips the plate."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from gate1 import frame, ZK, L
from gate2 import best, seeds
from yam_arena import ik
TIP, HALF = 0.013, 0.020

def tcp_for(xk, yk, th, s, a):
    """TCP so that the fingertips' top far corner touches the sole point ``s`` ahead of the shank axis."""
    c, sn = math.cos(th), math.sin(th)
    P = np.array([xk - s * c - L * sn, yk, ZK + s * sn - L * c])
    ap = np.array([math.sin(a), 0, -math.cos(a)])
    up = np.array([math.cos(a), 0, math.sin(a)])       # the hand's upper side
    return P - TIP * ap - HALF * up, P

for arm, yk in (("right", 0.11), ("left", 0.11)):
    for xk in (0.48, 0.52, 0.56):
        for a_deg in (90, 100):
            a = math.radians(a_deg)
            R = frame((math.sin(a), 0, -math.cos(a)), (0, -1, 0))
            for s in (0.05, 0.09, 0.14):
                q = None; row = []; ok = True
                for deg in (0, 10, 17, 25, 35, 45, 50):
                    p, P = tcp_for(xk, yk, math.radians(deg), s, a)
                    q, pe, re = best(arm, p, R, ([q] if q is not None else []) + seeds)
                    room = float(np.minimum(q - ik.LOWER, ik.UPPER - q).min())
                    good = pe < 3 and re < 2
                    row.append(f"{deg}:{'ok' if good else 'NO'}/{room:.2f}")
                print(f"{arm} holds +y foot, xk {xk} pitch {a_deg} s {s}: " + " ".join(row) + f"   tcp at 50: {np.round(p, 3)}")
# tipper: same-side (left) arm pushes the upright plate's top inward from outside: fingertip pointing down or leaning
print("tipper (left arm) at the +y plate's top, outside: pos (xk-0.12, 0.25 -> 0.17, 0.30)")
for xk in (0.48, 0.52, 0.56):
    for a_deg, cl in ((0, (1, 0, 0)), (0, (-1, 0, 0)), (30, (0, -1, 0)), (60, (0, -1, 0))):
        a = math.radians(a_deg)
        R = frame((math.sin(a), 0, -math.cos(a)), cl)
        row = []
        for y in (0.26, 0.17):
            q, pe, re = best("left", np.array([xk - 0.12, y, 0.30]), R, seeds)
            room = float(np.minimum(q - ik.LOWER, ik.UPPER - q).min())
            row.append(f"y{y}: {pe:.0f}mm {re:.0f}deg r{room:.2f}")
        print(f"  xk {xk} lean {a_deg} closing {cl}: " + "  ".join(row))
