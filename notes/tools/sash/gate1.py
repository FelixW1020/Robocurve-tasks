"""Offline gate 1: can each arm hold a 'fork' pose (closing axis in the vertical x-z plane, lower finger's pad against
the sash's interior face near its top edge) all the way from the sash lying flat (tilt 90) to upright (tilt 0)?
Positions in m from the arm-base midpoint, heights above the table."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

PIV = np.array([0.42, 0.0, 0.075])
TIPS = 0.013
def Ry(t):
    c, s = math.cos(t), math.sin(t)
    return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
def pose(t, phi, y, w, s=0.015, sign=1, xl=-0.0175, ztop=0.275):
    a = np.array([math.sin(phi), 0, -math.cos(phi)]); c = np.array([math.cos(phi), 0, math.sin(phi)])
    if t >= phi:
        E = PIV + Ry(t) @ np.array([xl, y, ztop]); tcp = E + (s - TIPS) * a + (w / 2) * c
    else:
        Fp = PIV + Ry(t) @ np.array([xl, y, ztop - s]); tcp = Fp - TIPS * a + (w / 2) * c
    return tcp, F.frame(a, sign * c)

def scan(arm, y, w, phis, sign):
    out = []; seed = None
    for t_deg in range(90, -8, -6):
        t = math.radians(t_deg); best = None
        for ph in phis(t_deg):
            tcp, R = pose(t, math.radians(ph), y, w, sign=sign)
            r = F.reach(arm, tcp, R)
            if r[0] < 1 and r[1] < 1 and (best is None or r[2] > best[1]): best = (ph, r[2], tcp)
        out.append((t_deg, best))
    return out

if __name__ == "__main__":
    for arm, y in (("left", 0.16), ("right", -0.16)):
        for sign in (1, -1):
            for w in (0.09, 0.06):
                res = scan(arm, y, w, lambda t: range(30, 91, 5), sign)
                line = " ".join(f"{t}:{'--' if b is None else f'{b[0]}/{b[1]:.2f}'}" for t, b in res)
                print(f"{arm} y{y:+.2f} sign{sign:+d} w{w}: tilt:pitch/room  {line}")
