"""Find a via pose that takes the right hand from READY to the approach pose of the clip nearest the robot without
passing through the assembled fan: joint-space moves READY -> via -> approach, clearance of every arm point from the
assembled fan's envelope (rear rim, front grille)."""
import math, os, sys
import numpy as np
TASK = "/Users/felixwang1020/wt-fan/tasks/put-a-table-fan-back-together"
sys.path.insert(0, TASK)
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
from yam_arena import station, task_file
from yam_arena.constants import READY
import armgeo as G

lot = sys.argv[1] if len(sys.argv) > 1 else "A"
arm = sys.argv[2] if len(sys.argv) > 2 else "right"
clip = int(sys.argv[3]) if len(sys.argv) > 3 else 1
os.environ["FAN_LOT"] = lot
T = task_file.load(TASK + "/task.py").module
import demo as D
K = T.K
fan = np.array([T.LAYOUT["fan"][0], T.LAYOUT["fan"][1], T.TOP + T.FAN_TOWEL[2]])
prof = [(0.0, K.BADGE_Z[1]), (K.BADGE_R, K.BADGE_Z[1]), (K.DOME[2][0], K.DOME[2][1]), (K.DOME[1][0], K.DOME[1][1]),
        (K.DOME[0][0], K.DOME[0][1]), (K.RIM_IN + 0.0045, K.BAND_Z), (K.RIM_IN + 0.0046, K.GRILLE_T), (K.RIM_OUT, K.GRILLE_T)]
PR, PZ = [a for a, _ in prof], [b for _, b in prof]

def outside(v):
    d = v - fan
    rho = np.hypot(d[:, 0], d[:, 1]); h = d[:, 2] - K.GRILLE_SEAT
    top = np.interp(rho, PR, PZ)
    inner = h - top
    outer = np.where(h > K.GRILLE_T, np.maximum(rho - K.RIM_OUT, h - K.GRILLE_T), rho - K.RIM_OUT)
    return float(np.where(rho >= K.RIM_OUT, outer, inner).min())

def clearance(qa, qb, n=24):
    worst, low = 9.0, 9.0
    for i in range(n + 1):
        q = qa + (qb - qa) * i / n
        pts = G.arm_points(arm, q, 0.0)
        for v in pts.values():
            worst = min(worst, outside(v)); low = min(low, float(v[:, 2].min()) - T.TOP)
    return worst, low

hand = D.Hand(arm, station.BASES[arm])
p = D.plan(T)
cl = p["clips"][clip]
before = cl["from"] + 0.03 * cl["r"] + 0.025 * D.UP
ready = np.array(READY, float)
best = []
for sg in (1.0, -1.0):
    rot = D.frame(D.DOWN, sg * cl["r"])
    qb = D.reach(hand, before, rot)
    if qb is None:
        continue
    print("direct", sg, "clear %.0f mm" % (1000 * clearance(ready, qb)[0]), flush=True)
    for x in (0.02, 0.06, 0.10, 0.14, 0.18):
        for y in ((-0.34, -0.30, -0.26, -0.22, -0.18) if arm == "right" else (0.34, 0.30, 0.26, 0.22, 0.18, 0.14)):
            for z in (0.20, 0.25, 0.30):
                for name, r in (("down", rot), ("lean", D.frame(np.array(D.DOWN, float) + 0.58 * np.array([1.0, 0, 0]), sg * cl["r"])),
                                ("fwd", D.frame(np.array([1.0, 0, -0.4]), (0, sg, 0)))):
                    qv = D.reach(hand, T.TOP * D.UP * 0 + np.array([x, y, T.TOP + z]), r)
                    if qv is None:
                        continue
                    c1, l1 = clearance(ready, qv); c2, l2 = clearance(qv, qb)
                    best.append((min(c1, c2), min(l1, l2), sg, x, y, z, name))
best.sort(reverse=True)
for b in best[:12]:
    print("clear %.0f mm, lowest %.0f mm: closing %+.0f via (%.2f, %.2f, %.2f) %s" % (1000 * b[0], 1000 * b[1], *b[2:]))
print(len(best), "candidates")
