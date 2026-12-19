"""One hand holds the helmet by its rim band, coming at it toward its middle: reach from a stand to the head, and the gap to the head."""
import sys, math, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog"); sys.path.insert(0, ".")
import fastik as F, armgeo as G
import helmkit as K

def fr(el, az):
    e, a = math.radians(el), math.radians(az)
    d = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    h = np.cross([0, 0, 1.0], d); h /= np.linalg.norm(h)
    return F.frame(d, np.cross(d, h))

HX = 0.28
HEADW = K.head_points() + np.array([HX, 0, F.TOP])
SEAT = K.RISE + K.RIM_UP
for arm, s in (("right", -1),):
    for phi, el in itertools.product((30, 45, 60, 75), (-20, -30)):
        g = np.array([-(K.A_OUT - 0.012) * math.cos(math.radians(phi)), s * (K.B_OUT - 0.012) * math.sin(math.radians(phi)), 0.013])
        R = fr(el, -s * phi)
        for sx, sy in itertools.product((0.22, 0.26, 0.30, 0.34), (0.20, 0.24, 0.28)):
            c0 = np.array([sx, s * sy, SEAT])
            way = [c0, c0 + (0, 0, 0.09), np.array([(sx + HX) / 2, s * sy / 2, SEAT + 0.09]), np.array([HX, 0, SEAT + 0.09]), np.array([HX, 0, SEAT])]
            rooms, gaps, seed, ok = [], [], None, True
            for c in way:
                r = F.reach(arm, tuple(c + g), R, seeds=([seed] if seed is not None else []) + F.SEEDS)
                if not (r[0] < 1 and r[1] < 1 and r[2] > 0.08): ok = False; break
                seed = r[3]; rooms.append(r[2])
                a = G.arm_points(arm, r[3], 0.4)
                gaps.append(min(np.sqrt(((p[:, None] - HEADW[None]) ** 2).sum(-1)).min() for p in a.values()))
            if ok:
                print(f"{arm} phi{phi} el{el} stand ({sx},{s*sy}): rooms", " ".join(f"{v:.2f}" for v in rooms), "; head gap mm", " ".join(f"{1000*v:.0f}" for v in gaps), flush=True)
print("done", flush=True)
