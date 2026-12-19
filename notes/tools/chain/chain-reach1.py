"""Door chain: can a hand-down gripper (fingers closing along y) hold the stud 1 cm in front of a vertical door face
that faces the robot?  Also leaned variants (top of the hand away from the door) and a level hand pointing +y / -y
along the door face with fingers closing vertically."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def lean(a_deg):
    a = math.radians(a_deg)          # approach points down and toward +x (hand body nearer the robot than its tips)
    return F.frame((math.sin(a), 0, -math.cos(a)), (0, 1, 0))

poses = [("down, closing y", lean(0)), ("lean 15, closing y", lean(15)), ("lean 30, closing y", lean(30))]
for arm in ("left", "right"):
    for name, R in poses:
        print(arm, name)
        for z in (0.06, 0.09, 0.12, 0.15):
            cells = []
            for x in (0.28, 0.32, 0.36, 0.40):
                for y in (-0.18, -0.12, -0.06, 0.0, 0.06, 0.12, 0.18):
                    r = F.reach(arm, (x, y, z), R)
                    cells.append(f"{r[2]:.2f}" if F.ok(r, 0.05) else " -- ")
                cells.append("|")
            print(f"  z {z*100:4.1f}: " + " ".join(cells))
