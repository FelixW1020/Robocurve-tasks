import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from gate1 import frame
from gate2 import best, seeds
from gate5 import tcp_for
from yam_arena import ik
a = math.radians(90)
for cl in ((0, -1, 0), (0, 1, 0)):
    R = frame((1, 0, 0), cl)
    for arm, yk in (("left", -0.11), ("right", -0.11)):
        for xk in (0.62, 0.66):
            q = None; row = []
            for deg in (0, 10, 17, 25, 35, 45, 50):
                p, P = tcp_for(xk, yk, math.radians(deg), 0.14, a)
                if cl[1] > 0:
                    p = p + [0, 0, 0.04]      # the hand's upper side is the other face
                q, pe, re = best(arm, p, R, ([q] if q is not None else []) + seeds)
                row.append(f"{deg}:{'ok' if pe < 3 and re < 2 else 'NO'}/{float(np.minimum(q - ik.LOWER, ik.UPPER - q).min()):.2f}")
            print(f"{arm} holds -y foot closing {cl} xk {xk}: " + " ".join(row))
for cl in ((0, -1, 0), (0, 1, 0)):
    for lean in (60, 40):
        R = frame((math.sin(math.radians(lean)), 0, -math.cos(math.radians(lean))), cl)
        for arm, sg in (("right", -1), ("left", 1)):
            row = []
            for y in (0.27, 0.18):
                q, pe, re = best(arm, np.array([0.66 - 0.14, sg * y, 0.28]), R, seeds)
                row.append(f"y{sg * y}: {pe:.0f}mm {re:.0f}deg r{float(np.minimum(q - ik.LOWER, ik.UPPER - q).min()):.2f}")
            print(f"tipper {arm} closing {cl} lean {lean}: " + "  ".join(row))
