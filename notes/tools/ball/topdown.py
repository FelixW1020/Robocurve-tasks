import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
def lean_frame(phi, lean):
    h = np.array([math.cos(phi), math.sin(phi), 0.0]); side = np.array([-math.sin(phi), math.cos(phi), 0.0])
    a = math.radians(lean)
    return F.frame(-np.array([0, 0, 1.0]) * math.cos(a) + h * math.sin(a), side)
def top(arm, x, y, R):
    best = 0.0
    for Rr in (R, R @ np.diag([-1.0, -1.0, 1.0])):
        z = 0.04
        while z < 0.7:
            pe, re, room, q = F.reach(arm, (x, y, z), Rr)
            if not (pe < 1.0 and re < 1.0): break
            best = max(best, z); z += 0.01
    return best
for (x, y) in ((0.28, -0.08), (0.27, -0.07)):
    print((x, y), "right hand straight down:", round(top("right", x, y, lean_frame(0, 0)), 2), "| leaning back 66:", round(top("right", x, y, lean_frame(0, 66)), 2))
