"""Focused search: helmet on a stand at the robot's left or right front; both hands on its rim band; path to the head; gaps to the head."""
import sys, math, itertools, os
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
gx, gy = -0.02, 0.095
for sx, sy, sz in itertools.product((0.18, 0.20, 0.22, 0.25), (0.20, 0.22, 0.24, 0.27, 0.30), (0.14,)):
    for el, azl, azr in ((-20, 45, 45), (-30, 45, 45), (-20, 30, 60), (-20, 60, 30), (-10, 45, 45), (-20, 20, 70)):
        way = [(sx, sy, sz), (sx, sy, sz + 0.09), (sx, sy, SEAT + 0.09), ((sx + HX) / 2, sy / 2, SEAT + 0.09), (HX, 0.0, SEAT + 0.09), (HX, 0.0, SEAT)]
        rooms, gaps, arms = [], [], []
        ok = True
        seedq = {"left": None, "right": None}
        for c in way:
            qs = {}
            for arm, s, az in (("left", 1, azl), ("right", -1, azr)):
                seeds = ([seedq[arm]] if seedq[arm] is not None else []) + F.SEEDS
                r = F.reach(arm, (c[0] + gx, c[1] + s * gy, c[2] + 0.013), fr(el, -s * az), seeds=seeds)
                if not (r[0] < 1 and r[1] < 1 and r[2] > 0.08): ok = False; break
                rooms.append(r[2]); qs[arm] = r[3]; seedq[arm] = r[3]
            if not ok: break
            a = G.arm_points("left", qs["left"], 0.4); b = G.arm_points("right", qs["right"], 0.4)
            arms.append(G.closest(a, b)[0])
            gaps.append(min(min(np.sqrt(((p[:, None] - HEADW[None]) ** 2).sum(-1)).min() for p in pts.values()) for pts in (a, b)))
        if ok:
            print(f"stand ({sx},{sy}) rim {sz}: el{el} azL{azl} azR{azr}: min room {min(rooms):.2f}; arm-arm mm", " ".join(f"{1000*v:.0f}" for v in arms), "; head gap mm", " ".join(f"{1000*v:.0f}" for v in gaps), flush=True)
print("done", flush=True)
