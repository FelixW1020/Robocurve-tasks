import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/case23")
from gate1 import *   # noqa
def R_fd(down, tilt):   # hand pointing forward and `down` degrees below level; fingers one above the other, closing along the box's normal (box tilted `tilt`)
    a, t = math.radians(down), math.radians(tilt)
    return F.frame((math.cos(a), 0, -math.sin(a)), (math.sin(t), 0, math.cos(t)))
def R_side(arm, roll):  # hand leaning `roll` degrees out to its own side, fingers closed along x
    s = 1 if arm == "left" else -1; r = math.radians(roll)
    return F.frame((0, -s * math.sin(r), -math.cos(r)), (1, 0, 0))
for y0 in (0.0, 0.05, 0.08):
    print("== scene centre line y", y0)
    print("  right pusher (down, closing y), tip 1.5 mm up:", [(x, "ok" if F.ok(r := F.reach("right", tool((x, y0, 0.0015), rot(0)), rot(0))) else "NO", round(r[2], 2)) for x in (0.14, 0.17, 0.25, 0.345)])
    print("  left pinch near the mouth (down, closing y):", [(z, "ok" if F.ok(r := F.reach("left", tool((0.362, y0, z), rot(0)), rot(0))) else "NO", round(r[2], 2)) for z in (0.003, 0.03, 0.05, 0.07)])
    for roll in (25, 40):
        Rs = R_side("left", roll)
        r = F.reach("left", tool((0.437, y0, 0.002), Rs), Rs)
        rp = F.reach("right", tool((0.342, y0, 0.0015), rot(0)), rot(0))
        d = G.closest(G.arm_points("right", rp[3], 0.53), G.arm_points("left", r[3], 0.0)) if F.ok(r) and F.ok(rp) else (9, "", "")
        print(f"  left backstop behind the box, leaning {roll}: {'ok' if F.ok(r) else 'NO'} room {r[2]:.2f}; clearance to the pusher at the mouth {1000*d[0]:.0f} mm ({d[1]}/{d[2]})")
    for down in (20, 35, 50):
        R = R_fd(down, 35)
        row = []
        for tip in ((0.315, y0, 0.03), (0.335, y0, 0.055), (0.345, y0, 0.07)):
            r = F.reach("right", tool(tip, R), R)
            l = F.reach("left", tool((0.362, y0, 0.045), rot(0)), rot(0))
            d = G.closest(G.arm_points("right", r[3], 0.27), G.arm_points("left", l[3], 0.70)) if F.ok(r) and F.ok(l) else (9, "", "")
            row.append(f"{'ok' if F.ok(r) else 'NO'} room {r[2]:.2f} clr {1000*d[0]:.0f}")
        print(f"  right closing hand, forward and {down} down, fingers one above the other:", "; ".join(row))
