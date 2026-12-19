"""Door chain reach: fingers pointing at the door (+x) and down by a tilt, closing along y (a fingertip pinch on the
stud's disc).  Best joint room over both closing signs; '--' under 0.05 rad."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def best(arm, p, ap, cl):
    out = -1
    for s in (1, -1):
        r = F.reach(arm, p, F.frame(ap, tuple(s * c for c in cl)))
        if F.ok(r, 0.05): out = max(out, r[2])
    return out

YS = (-0.14, -0.10, -0.06, -0.02, 0.02, 0.06, 0.10, 0.14)
for arm in ("right", "left"):
    for tilt in (0, 30, 50, 70):
        t = math.radians(tilt); ap = (math.cos(t), 0, -math.sin(t))
        print(arm, "tilt", tilt, " y:", YS)
        for x in (0.32, 0.35):
            for z in (0.08, 0.11, 0.14):
                cells = [best(arm, (x, y, z), ap, (0, 1, 0)) for y in YS]
                print(f"  x {x:.2f} z {z*100:4.1f}: " + " ".join(f"{b:.2f}" if b > 0 else " -- " for b in cells))
