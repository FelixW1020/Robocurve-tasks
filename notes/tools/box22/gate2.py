"""Reach of the stage-2 fingertip poses (lid flaps, raising the lid, the corner support, the front flap, the press)."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
TIP, ZB, H, S = 0.0127, 0.038 + 0.0016, 0.0508, 0.254
def chk(name, arm, tips, a, cls):
    a = np.array(a, float); a /= np.linalg.norm(a); out = []
    best_all = None
    for cl in cls:
        c = np.array(cl, float); c = c - a * (c @ a)
        if np.linalg.norm(c) < 0.3: continue
        for sg in (1, -1):
            rs = [F.reach(arm, np.array(t, float) - TIP * a, F.frame(a, sg * c)) for t in tips]
            key = (all(F.ok(r, 0.05) for r in rs), min(r[2] for r in rs))
            if best_all is None or key > best_all[0]: best_all = (key, rs)
    rs = best_all[1]
    print(f"  {name:40s} {arm:5s}", ["ok%.2f" % r[2] if F.ok(r, 0.05) else "NO(%.0f,%.0f)" % (r[0], r[1]) for r in rs])
for lot, cx, cy in (("A", 0.36, 0.0), ("B", 0.375, 0.015)):
    xf = cx - S / 2; print("== layout", lot)
    W = lambda x_in, y, z: (xf + x_in, cy + y, ZB + z)
    s45, c45 = math.sin(math.radians(45)), math.cos(math.radians(45))
    for arm, s in (("left", 1), ("right", -1)):
        chk("lid side flap (lean in 45)", arm, [W(S + H + 0.047, s * 0.165, -0.012), W(S + H + 0.047, s * 0.150, 0.01), W(S + H + 0.047, s * 0.128, 0.035)], (0, -s * s45, -c45), ((0, -s * c45, s45),))
    for L in (45, 60):
        sl, cl = math.sin(math.radians(L)), math.cos(math.radians(L))
        chk(f"raise lid (lean fwd {L})", "right", [W(S + 0.0908, -0.107, -0.009), W(S + 0.064, -0.107, 0.064), W(S + 0.007, -0.107, 0.0908), W(S - 0.010, -0.107, 0.087)], (sl, 0, -cl), ((cl, 0, sl),))
        chk(f"raise lid (lean fwd {L})", "left", [W(S + 0.0908, 0.107, -0.009), W(S + 0.064, 0.107, 0.064), W(S + 0.007, 0.107, 0.0908), W(S - 0.010, 0.107, 0.087)], (sl, 0, -cl), ((cl, 0, sl),))
    for arm, s in (("left", 1), ("right", -1)):
        d = 0.232
        tips = [W(S - d * math.cos(math.radians(al)), s * 0.110, H + d * math.sin(math.radians(al)) - 0.0056) for al in (25, 12, 2.5)]
        for L in (30, 45, 60):
            sl, cl = math.sin(math.radians(L)), math.cos(math.radians(L))
            chk(f"corner support (lean in {L})", arm, tips, (0, -s * sl, -cl), ((0, -s * cl, sl),))
    for arm, s in (("right", -1), ("left", 1)):
        tips = [W(-0.006, s * 0.05, 0.185), W(0.012, s * 0.05, 0.150), W(0.020, s * 0.05, 0.117)]
        chk("front flap (down)", arm, tips, (0, 0, -1), ((1, 0, 0), (0, 1, 0)))
        chk("front flap (lean fwd 30)", arm, tips, (0.5, 0, -0.866), ((0.866, 0, 0.5), (0, 1, 0)))
        chk("front flap (lean in 30)", arm, tips, (0, -s * 0.5, -0.866), ((1, 0, 0), (0, -s * 0.866, 0.5)))
        chk("press lid (down)", arm, [W(0.05, s * 0.05, H + 0.02), W(0.05, s * 0.05, H + 0.0)], (0, 0, -1), ((1, 0, 0), (0, 1, 0)))
        chk("press lid (lean in 30)", arm, [W(0.05, s * 0.05, H + 0.02), W(0.05, s * 0.05, H + 0.0)], (0, -s * 0.5, -0.866), ((1, 0, 0), (0, -s * 0.866, 0.5)))
