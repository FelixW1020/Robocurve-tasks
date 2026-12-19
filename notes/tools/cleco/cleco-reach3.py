"""Right hand level, pointing left (+y), fingers closing vertically: the pose for pliers held on edge, pointing away
from the robot, with the fastener pointing down. Also the straight-down pick of pliers lying flat."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
for name, R in (("level +y, closing z", F.frame((0, 1, 0), (0, 0, 1))), ("level +y, closing -z", F.frame((0, 1, 0), (0, 0, -1))),
                ("level +x, closing z", F.frame((1, 0, 0), (0, 0, 1))), ("level +x, closing -z", F.frame((1, 0, 0), (0, 0, -1)))):
    print("right", name)
    for z in (0.06, 0.09, 0.12, 0.15, 0.18):
        cells = []
        for x in (0.16, 0.20, 0.24, 0.28, 0.32):
            for y in (-0.20, -0.14, -0.08, -0.02):
                r = F.reach("right", (x, y, z), R)
                cells.append(f"{r[2]:.2f}" if F.ok(r, 0.05) else " -- ")
            cells.append("|")
        print(f"  z {z*100:4.1f}: " + " ".join(cells))
