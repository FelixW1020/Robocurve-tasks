"""Door chain reach: best joint room over both closing signs, for the poses that can pinch a stud whose axis is along x
(the door's inside face faces the robot).  Table: room in rad, '--' where no solution with 0.05 rad of room."""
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

def lean(a):                      # hand body nearer the robot than its tips
    a = math.radians(a); return (math.sin(a), 0, -math.cos(a))

poses = [("down, closing y", lean(0), (0, 1, 0)), ("lean 20, closing y", lean(20), (0, 1, 0)),
         ("lean 40, closing y", lean(40), (0, 1, 0)), ("level +x, closing y", (1, 0, 0), (0, 1, 0)),
         ("level +x, closing z", (1, 0, 0), (0, 0, 1)), ("level along y (inward), closing z", None, (0, 0, 1))]
XS = (0.26, 0.30, 0.34, 0.38); YS = (-0.20, -0.14, -0.08, -0.02, 0.04, 0.10)
for arm in ("right", "left"):
    for name, ap, cl in poses:
        if ap is None: ap = (0, 1, 0) if arm == "right" else (0, -1, 0)
        print(arm, name, " x:", XS, " y:", YS if arm == "right" else tuple(-y for y in YS))
        for z in (0.07, 0.10, 0.13, 0.16):
            cells = []
            for x in XS:
                for y in YS:
                    yy = y if arm == "right" else -y
                    b = best(arm, (x, yy, z), ap, cl)
                    cells.append(f"{b:.2f}" if b > 0 else " -- ")
                cells.append("|")
            print(f"  z {z*100:4.1f}: " + " ".join(cells))
