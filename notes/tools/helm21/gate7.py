"""Where can the helmet start (on a stand) so that both hands hold its rim band from there to the head?"""
import sys, math, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def fr(el, az):
    e, a = math.radians(el), math.radians(az)
    d = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    h = np.cross([0, 0, 1.0], d); h /= np.linalg.norm(h)
    return F.frame(d, np.cross(d, h))

RISE, RIM, HX = 0.060, 0.203, 0.28
gx, gy = -0.02, 0.095
for sx, sy, sz in itertools.product((0.20, 0.25, 0.30), (-0.24, -0.20, -0.16, 0.16, 0.20), (0.085, 0.14)):
    for el, azl, azr in ((-30, 45, 45), (-30, 60, 30), (-30, 30, 60), (-30, 75, 20), (-30, 20, 75), (-45, 60, 30), (-20, 45, 45)):
        way = [(sx, sy, sz), (sx, sy, sz + 0.09), (sx, sy, RISE + RIM + 0.09), ((sx + HX) / 2, sy / 2, RISE + RIM + 0.09), (HX, 0.0, RISE + RIM + 0.09), (HX, 0.0, RISE + RIM)]
        rooms = []
        for c in way:
            for arm, s, az in (("left", 1, azl), ("right", -1, azr)):
                r = F.reach(arm, (c[0] + gx, c[1] + s * gy, c[2] + 0.013), fr(el, -s * az), seeds=F.SEEDS[:6])
                rooms.append(r[2] if (r[0] < 1 and r[1] < 1) else -1)
        if min(rooms) >= 0.08:
            print(f"stand ({sx},{sy}) rim {sz}: el{el} azL{azl} azR{azr}: min room {min(rooms):.2f}", " ".join(f"{v:.2f}" for v in rooms), flush=True)
print("done", flush=True)
