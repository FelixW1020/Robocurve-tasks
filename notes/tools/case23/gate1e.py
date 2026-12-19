import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/case23")
from gate1 import *   # noqa
px = 0.215
for sx in (0.032, 0.036, 0.040):
    for pr, pl in ((30, -20), (35, -20), (30, -10), (40, -25), (45, -20)):
        r = F.reach("right", tool((px - sx + 0.0095 * math.tan(math.radians(pr)), 0, 0.005), rot(pr)), rot(pr))
        l = F.reach("left", tool((px + sx + 0.0095 * math.tan(math.radians(pl)), 0, 0.004), rot(pl)), rot(pl))
        if F.ok(r) and F.ok(l):
            d = G.closest(G.arm_points("right", r[3], 0.70), G.arm_points("left", l[3], 0.70))
            print(f"pads at +-{1000*sx:.0f} mm, pitch R {pr} L {pl}: room R {r[2]:.2f} L {l[2]:.2f}; closest {1000*d[0]:.0f} mm ({d[1]}/{d[2]})")
        else:
            print(f"pads at +-{1000*sx:.0f} mm, pitch R {pr} L {pl}: reach {'R ok' if F.ok(r) else 'R NO'} {'L ok' if F.ok(l) else 'L NO'}")
