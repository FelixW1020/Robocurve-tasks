"""Offline reach study for the Cleco task: right hand straight down, fingers closing across the table (y), holding
flat-lying pliers that point away from the robot. Heights are of the tool point above the table."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

down = F.frame((0, 0, -1), (0, 1, 0))
print("right hand down, closing along y; cell = joint room (rad) or -- if unreachable")
for yaw in (0, -12, 12, -25, 25):
    R = rz(math.radians(yaw)) @ down
    print(f"yaw {yaw:+d} deg")
    for z in (0.010, 0.06, 0.10, 0.14, 0.18, 0.22):
        row = []
        for x in (0.22, 0.28, 0.34, 0.40, 0.46):
            cells = []
            for y in (-0.20, -0.12, -0.04, 0.04):
                r = F.reach("right", (x, y, z), R)
                cells.append(f"{r[2]:.2f}" if F.ok(r, 0.05) else " -- ")
            row.append("/".join(cells))
        print(f"  z {z*100:4.1f} cm  x22..46: " + "   ".join(row))
print("left hand, level, pointing right (-y), closing vertical (pinching a plate edge from above/below) and closing along x")
for name, R in (("level -y, closing z", F.frame((0, -1, 0), (0, 0, 1))), ("level -y, closing x", F.frame((0, -1, 0), (1, 0, 0))), ("down, closing y", F.frame((0, 0, -1), (0, 1, 0))), ("down, closing x", F.frame((0, 0, -1), (1, 0, 0)))):
    print(name)
    for z in (0.06, 0.10, 0.14, 0.18, 0.22):
        cells = []
        for x in (0.28, 0.34, 0.40):
            for y in (0.02, 0.08, 0.14):
                r = F.reach("left", (x, y, z), R)
                cells.append(f"{r[2]:.2f}" if F.ok(r, 0.05) else " -- ")
        print(f"  z {z*100:4.1f}: " + " ".join(cells))
