"""Where can a hand press the base down? Tip end on the base's top; several leans. Layout A (front crease x 0.233) and B."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
TIP, zb = 0.0127, 0.038 + 0.0032
for lot, xf, cy in (("A", 0.233, 0.0), ("B", 0.248, 0.015)):
    print("== layout", lot)
    for name, appr_fn in (("down", lambda s: (0, 0, -1)), ("fwd20", lambda s: (math.sin(math.radians(20)), 0, -math.cos(math.radians(20)))),
                          ("fwd40", lambda s: (math.sin(math.radians(40)), 0, -math.cos(math.radians(40)))),
                          ("in30", lambda s: (0, -s * 0.5, -0.866)), ("out30", lambda s: (0, s * 0.5, -0.866))):
        for arm, s in (("left", 1), ("right", -1)):
            row = []
            for x_in in (0.05, 0.09, 0.13, 0.17):
                for y in (0.03, 0.07):
                    a = np.array(appr_fn(s), float); a /= np.linalg.norm(a)
                    tip = np.array([xf + x_in, cy + s * y, zb])
                    best = None
                    for cl in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
                        c = np.array(cl, float)
                        if abs(c @ a) > 0.9: continue
                        r = F.reach(arm, tip - TIP * a, F.frame(a, c))
                        k = (F.ok(r, 0.05), r[2])
                        if best is None or k > best: best = k
                    row.append("%.2f" % best[1] if best[0] else " -- ")
            print(f"  {name:6s} {arm:5s} x_in 5,9,13,17 cm (y 3 / 7 cm): {row}")
