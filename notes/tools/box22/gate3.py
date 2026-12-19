"""Reach: folding the lid's side flaps forward while the lid stands; the front stopper under the standing lid."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
TIP, ZB, H, S = 0.0127, 0.038 + 0.0016, 0.0508, 0.254
def chk(name, arm, tips, a, cls):
    a = np.array(a, float); a /= np.linalg.norm(a); best_all = None
    for cl in cls:
        c = np.array(cl, float); c = c - a * (c @ a)
        if np.linalg.norm(c) < 0.3: continue
        for sg in (1, -1):
            rs = [F.reach(arm, np.array(t, float) - TIP * a, F.frame(a, sg * c)) for t in tips]
            key = (all(F.ok(r, 0.05) for r in rs), min(r[2] for r in rs))
            if best_all is None or key > best_all[0]: best_all = (key, rs)
    print(f"  {name:44s} {arm:5s}", ["ok%.2f" % r[2] if F.ok(r, 0.05) else "NO(%.0f,%.0f)" % (r[0], r[1]) for r in best_all[1]])
for lot, cx, cy in (("A", 0.36, 0.0), ("B", 0.375, 0.015)):
    xf = cx - S / 2; print("== layout", lot)
    W = lambda x_in, y, z: (xf + x_in, cy + y, ZB + z)
    for arm, s in (("left", 1), ("right", -1)):
        for zz in (0.075, 0.10):
            tips = [W(S + 0.015, s * 0.19, H + zz), W(S + 0.015, s * 0.145, H + zz), W(S - 0.02, s * 0.135, H + zz), W(S - 0.04, s * 0.118, H + zz)]
            for L in (30, 45, 60):
                sl, cl = math.sin(math.radians(L)), math.cos(math.radians(L))
                chk(f"flap pull z+{zz} (lean in {L}, flat to x)", arm, tips, (0, -s * sl, -cl), ((1, 0, 0),))
            chk(f"flap pull z+{zz} (down)", arm, tips, (0, 0, -1), ((1, 0, 0), (0, 1, 0)))
        # stopper under the standing lid: tip on the lid's inside face 10 cm up from the hinge, lid 80 -> 25 degrees
        for L in (30, 45, 60):
            sl, cl = math.sin(math.radians(L)), math.cos(math.radians(L))
            tips = [W(S - 0.10 * math.cos(math.radians(al)) - 0.006, s * 0.05, H + 0.10 * math.sin(math.radians(al)) - 0.004) for al in (80, 60, 40, 25)]
            chk(f"stopper (lean fwd {L})", arm, tips, (sl, 0, -cl), ((cl, 0, sl), (0, 1, 0)))
