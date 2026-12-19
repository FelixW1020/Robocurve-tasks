import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/case23")
from gate1 import *   # noqa
print("C2 pair: right pusher at the mouth x 0.342, left on the box; pitch + = hand's body toward the robot")
for xl in (0.365, 0.39, 0.415):
    for pr in (0, 20, 35, 50):
        row = []
        for pl in (-35, -20, 0, 20):
            r, l = rch("right", (0.342, 0, 0.0015), pr), rch("left", (xl, 0, 0.003), pl)
            if not (F.ok(r) and F.ok(l)):
                row.append(f"L{pl}: reach {'R' if not F.ok(r) else ''}{'L' if not F.ok(l) else ''} no"); continue
            d = G.closest(G.arm_points("right", r[3], 0.53), G.arm_points("left", l[3], 0.70))
            row.append(f"L{pl}: {1000*d[0]:.0f} mm {d[1][:4]}/{d[2][:4]}")
        print(f"  left x {xl} R pitch {pr}: " + "; ".join(row))
print("D2 squaring the ends: right at x 0.1745, left at x 0.2665")
for pr in (0, 20, 35, 50):
    row = []
    for pl in (-35, -20, 0):
        r, l = rch("right", (0.1745, 0, 0.0015), pr), rch("left", (0.2665, 0, 0.0015), pl)
        if not (F.ok(r) and F.ok(l)):
            row.append(f"L{pl}: reach no"); continue
        d = G.closest(G.arm_points("right", r[3], 0.53), G.arm_points("left", l[3], 0.53))
        row.append(f"L{pl}: {1000*d[0]:.0f} mm {d[1][:4]}/{d[2][:4]}")
    print(f"  R pitch {pr}: " + "; ".join(row))
print("F right hand alone, pitched back, along the push path (fingertip ends 1.5 mm up)")
for pr in (20, 35, 50):
    print("  pitch", pr, [(x, "ok" if F.ok(r := rch("right", (x, 0, 0.0015), pr)) else "NO", round(r[2], 2)) for x in (0.14, 0.17, 0.22, 0.30, 0.345)])
