"""L holding a strap's faces rigidly: closing axis in the y-z plane (the strap's face normal), approach on a cone about x.
approach = cos(el) x + sin(el) (0, cos psi, sin psi); closing = +-(0, -sin psi, cos psi)."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
c, s = math.cos, math.sin
def best(arm, p, a, cl):
    out = -1.0
    for sign in (1.0, -1.0):
        r = F.reach(arm, np.array(p, float), F.frame(a, sign * cl))
        if r[0] < 1.0 and r[1] < 1.0:
            out = max(out, r[2])
    return out
arm = sys.argv[1] if len(sys.argv) > 1 else "left"
X = 0.27
pts = [(X, 0.13, 0.13), (X, 0.06, 0.13), (X, 0.05, 0.085), (X, 0.03, 0.06), (X, 0.0, 0.06), (X, -0.03, 0.07), (X, -0.04, 0.11), (X, 0.0, 0.14)]
if arm == "right":
    pts = [(p[0], -p[1], p[2]) for p in pts]
print(arm, " " * 12, " ".join(f"({p[1]:+.2f},{p[2]:.3f})" for p in pts))
for el in (0, 15, 30, 45, 60):
    for psi in range(0, 360, 30):
        e, q = math.radians(el), math.radians(psi)
        a = np.array([c(e), s(e) * c(q), s(e) * s(q)])
        cl = np.array([0.0, -s(q), c(q)])
        row = [best(arm, p, a, cl) for p in pts]
        print(f"el {el:2d} psi {psi:3d}    ", " ".join(("     --     " if v < 0 else f"    {v:.2f}    ") for v in row))
    if el == 0:
        print("(el 0: psi only sets the closing axis)")
