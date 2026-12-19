import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from gate1 import frame
from gate2 import best, seeds
from gate5 import tcp_for
from yam_arena import ik
a = math.radians(90)
R = frame((math.sin(a), 0, -math.cos(a)), (0, -1, 0))
for arm in ("right", "left"):
    for xk in (0.58, 0.62, 0.66):
        for s in (0.05, 0.105, 0.14):
            q = None; row = []
            for deg in (0, 10, 17, 25, 35, 45, 50):
                p, P = tcp_for(xk, 0.11, math.radians(deg), s, a)
                q, pe, re = best(arm, p, R, ([q] if q is not None else []) + seeds)
                room = float(np.minimum(q - ik.LOWER, ik.UPPER - q).min())
                row.append(f"{deg}:{'ok' if pe < 3 and re < 2 else 'NO'}/{room:.2f}")
            print(f"{arm} holds +y foot, xk {xk} s {s}: " + " ".join(row))
R60 = frame((math.sin(math.radians(60)), 0, -math.cos(math.radians(60))), (0, -1, 0))
for xk in (0.58, 0.62, 0.66):
    row = []
    for y in (0.27, 0.17):
        q, pe, re = best("left", np.array([xk - 0.12, y, 0.30]), R60, seeds)
        row.append(f"y{y}: {pe:.0f}mm {re:.0f}deg r{float(np.minimum(q - ik.LOWER, ik.UPPER - q).min()):.2f}")
    print(f"tipper left xk {xk}: " + "  ".join(row))
