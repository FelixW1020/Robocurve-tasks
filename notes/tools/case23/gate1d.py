import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/case23")
from gate1 import *   # noqa
def R_side(arm, roll, pitch=0.0):  # hand leaning `roll` degrees out to its own side, fingers closed along x
    s = 1 if arm == "left" else -1; r = math.radians(roll)
    return F.frame((0, -s * math.sin(r), -math.cos(r)), (-s, 0, 0))
for shift in (0.0, -0.03, -0.05):
    xm = 0.328 + shift; xe = xm + 0.0914
    print(f"== mouth at x {xm:.3f}, box end {xe:.3f}")
    print("  right pusher vertical along the path:", [(round(x, 3), "ok" if F.ok(r := F.reach("right", tool((x, 0, 0.001), rot(0)), rot(0))) else "NO", round(r[2], 2)) for x in (xm - 0.19, xm - 0.10, xm + 0.002)])
    rp = F.reach("right", tool((xm + 0.002, 0, 0.001), rot(0)), rot(0))
    for roll in (20, 30, 40, 50):
        Rs = R_side("left", roll)
        for z in (0.002, 0.012):
            r = F.reach("left", tool((xe + 0.004, 0, z), Rs), Rs)
            d = G.closest(G.arm_points("right", rp[3], 0.55), G.arm_points("left", r[3], 0.0)) if F.ok(r) and F.ok(rp) else (9, "", "")
            print(f"  left backstop roll {roll} tip z {z}: {'ok' if F.ok(r) else 'NO'} room {r[2]:.2f} err {r[0]:.1f} mm; clearance to the pusher at the mouth {1000*d[0]:.0f} mm ({d[1]}/{d[2]})")
    print("  left pinch near the mouth (down, closing y):", [(z, "ok" if F.ok(r := F.reach("left", tool((xm + 0.0345, 0, z), rot(0)), rot(0))) else "NO", round(r[2], 2)) for z in (0.004, 0.03, 0.045)])
    for down in (35,):
        a = math.radians(down); R = F.frame((math.cos(a), 0, -math.sin(a)), (math.sin(a - math.radians(15)), 0, math.cos(a - math.radians(15))))
        row = []
        for tip in ((xm - 0.03, 0, 0.03), (xm, 0, 0.045)):
            r = F.reach("right", tool(tip, R), R)
            l = F.reach("left", tool((xm + 0.0345, 0, 0.024), rot(0)), rot(0))
            d = G.closest(G.arm_points("right", r[3], 0.27), G.arm_points("left", l[3], 0.70)) if F.ok(r) and F.ok(l) else (9, "", "")
            row.append(f"{'ok' if F.ok(r) else 'NO'} room {r[2]:.2f} clr {1000*d[0]:.0f}")
        print(f"  right closing hand, forward and {down} down:", "; ".join(row))
