import sys, math, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog"); sys.path.insert(0, ".")
import fastik as F, armgeo as G, helmkit as K
from yam_arena.constants import READY
q = np.array(READY, float)
L = G.arm_points("left", q, 1.0, skip=()); Rr = G.arm_points("right", q, 1.0, skip=())
allL = np.vstack(list(L.values())); print("left arm at READY: x", allL[:, 0].min().round(3), allL[:, 0].max().round(3), "y", allL[:, 1].min().round(3), allL[:, 1].max().round(3), "z above table", (allL[:, 2].min() - F.TOP).round(3), (allL[:, 2].max() - F.TOP).round(3))
for n, p in L.items(): print("  ", n, "x", p[:, 0].min().round(3), p[:, 0].max().round(3), "y", p[:, 1].min().round(3), p[:, 1].max().round(3), "z", (p[:, 2].min() - F.TOP).round(3), (p[:, 2].max() - F.TOP).round(3))
HP = K.helmet_points(); HEADW = K.head_points() + np.array([0.28, 0, F.TOP])
for sx, sy, rim in itertools.product((0.14, 0.17, 0.20, 0.23), (0.185, 0.20, 0.215), (0.264, 0.20, 0.14)):
    pts = HP + np.array([sx, sy, F.TOP + rim])
    dl = np.sqrt(((allL[:, None] - pts[None]) ** 2).sum(-1)).min(); dh = np.sqrt(((HEADW[:, None] - pts[None]) ** 2).sum(-1)).min()
    print(f"stand ({sx},{sy}) rim {rim}: helmet to left arm {1000*dl:.0f} mm, to head {1000*dh:.0f} mm")
