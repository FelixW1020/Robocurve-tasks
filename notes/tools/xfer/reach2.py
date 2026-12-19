import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as A

def info(arm, p, L, cl=(0, -1, 0)):
    ap = (math.sin(math.radians(L)), 0, -math.cos(math.radians(L)))
    R = F.frame(ap, cl)
    r = F.reach(arm, p, R)
    if not F.ok(r, room=0.03):
        return "  no (err %.1f mm %.1f deg room %.2f)" % (r[0], r[1], r[2])
    pts = A.arm_points(arm, r[3], grip=0.13, skip=("link1",))
    tcp = np.array([p[0], p[1], p[2] + F.TOP])
    fr = {n: 100 * float(v[:, 0].max() - tcp[0]) for n, v in pts.items()}
    low = {n: 100 * float(v[:, 2].min() - F.TOP) for n, v in pts.items()}
    k = max(fr, key=fr.get); kl = min(low, key=low.get)
    return "  ok room %.2f front %+.1f cm (%s) lowest %.1f cm (%s)" % (r[2], fr[k], k, low[kl], kl)

if __name__ == "__main__":
    print("front vs lean at (0.31,-0.05,0.14)")
    for L in (15, 20, 25, 30, 35, 40, 45):
        print(L, info("right", (0.31, -0.05, 0.14), L))
    print("pickup lean 75/70/65 at z 0.0245")
    for L in (65, 70, 75, 80):
        for y in (-0.15, -0.10, -0.05, 0.0):
            print(L, y, info("right", (0.305, y, 0.0245), L))
    print("work at source lean 30")
    for y in (-0.45, -0.40, -0.35, -0.30, -0.25):
        for z in (0.118, 0.155):
            print(y, z, info("right", (0.31, y, z), 30))
    print("work at field lean 30")
    for y in (-0.10, -0.05, 0.0, 0.05):
        for z in (0.137, 0.17):
            print(y, z, info("right", (0.31, y, z), 30))
