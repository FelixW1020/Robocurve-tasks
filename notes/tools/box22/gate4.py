"""Reach of a lean-in hand lifting the back wall by its side overhang and pushing the lid over, for several box places."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
TIP, ZB, H, S = 0.0127, 0.038 + 0.0016, 0.0508, 0.254
def best(arm, tips, a, cls):
    a = np.array(a, float); a /= np.linalg.norm(a); out = None
    for cl in cls:
        c = np.array(cl, float); c = c - a * (c @ a)
        if np.linalg.norm(c) < 0.3: continue
        for sg in (1, -1):
            rs = [F.reach(arm, np.array(t, float) - TIP * a, F.frame(a, sg * c)) for t in tips]
            key = (sum(F.ok(r, 0.05) for r in rs), min(r[2] for r in rs))
            if out is None or key > out[0]: out = (key, rs)
    return ["ok%.2f" % r[2] if F.ok(r, 0.05) else "NO(%.0f,%.0f)" % (r[0], r[1]) for r in out[1]]
for cx in (0.36, 0.33, 0.30):
    xf = cx - S / 2; print(f"== base centre x {cx}")
    W = lambda x_in, y, z: (xf + x_in, y, ZB + z)
    for arm, s in (("left", 1),):
        for L in (30, 45, 60):
            sl, cl = math.sin(math.radians(L)), math.cos(math.radians(L))
            tips = [W(0.280, s * 0.150, -0.014), W(0.280, s * 0.108, -0.012), W(0.268, s * 0.105, 0.030), W(0.262, s * 0.105, 0.085), W(0.235, s * 0.105, 0.095)]
            print(f"  back wall lift + lid push, lean in {L}: ", best(arm, tips, (0, -s * sl, -cl), ((1, 0, 0), (0, -s * cl, sl))))
        # stage-1 extremes for this place: front lift approach and start (lean fwd 45), tab sweep (down), straddle (down, closing x)
        sl = cl = math.sqrt(0.5)
        print("  front lift (lean fwd 45) right: ", best("right", [W(-0.140, -0.10, 0.030), W(-0.030, -0.10, -0.012), W(-0.008, -0.10, 0.030)], (sl, 0, -cl), ((cl, 0, sl),)))
        print("  tab sweep (down) left: ", best("left", [W(-0.040, 0.19, 0.094), W(-0.040, 0.145, 0.014), W(-0.012, 0.09, 0.014)], (0, 0, -1), ((1, 0, 0), (0, 1, 0))))
        print("  straddle (down, closing x) left: ", best("left", [W(0.0036, 0.095, 0.135), W(0.0036, 0.095, 0.016)], (0, 0, -1), ((1, 0, 0),)))
        print("  roll leaf (down, closing x) left: ", best("left", [W(-0.022, 0.095, 0.130), W(0.05, 0.095, 0.062), W(0.021, 0.095, 0.018)], (0, 0, -1), ((1, 0, 0),)))
        print("  wall fold (lean in 45) left: ", best("left", [W(0.107, 0.127 + 0.10, 0.04), W(0.107, 0.127 + 0.036, -0.012), W(0.107, 0.13, 0.03)], (0, -sl, -cl), ((0, -cl, sl),)))
        print("  corner support (lean in 45) left: ", best("left", [W(0.0437, 0.110, 0.143), W(0.022, 0.110, 0.057)], (0, -sl, -cl), ((0, -cl, sl),)))
