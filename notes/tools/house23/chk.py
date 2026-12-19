import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as G
a = math.radians(18)
R = F.frame((0, -math.sin(a), -math.cos(a)), -np.array([0, math.cos(a), -math.sin(a)]))
p = np.array([0.336, 0.031, 0.125])
r = F.reach("left", p, R); q = r[3]
for grip in (0.0, 0.1, 1.0):
    pts = G.arm_points("left", q, grip)
    for n in ("tip_left", "tip_right", "gripper", "link5", "link4"):
        loc = (pts[n] - p) @ R   # in tool frame: x closing, y width, z approach
        print(grip, n, "min", np.round(loc.min(0) * 1000, 1), "max", np.round(loc.max(0) * 1000, 1))
