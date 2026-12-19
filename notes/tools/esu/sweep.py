import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/esu")
import fastik as F
from reach import frame, best
from yam_arena.constants import READY
seeds = [np.array(READY, float)]
for q6 in (-2.0, -1.0, 1.0, 2.0):
    s = np.array(READY, float); s[5] = q6; seeds.append(s)
print("grasp reach (right hand, top-down, z 16 and 52 and 100 mm): closing = yaw-90")
for (x, y) in ((0.38, 0.0), (0.36, 0.0), (0.35, -0.02), (0.34, 0.0), (0.33, 0.03), (0.36, 0.03), (0.30, 0.05), (0.30, -0.094), (0.43, -0.30)):
    row = []
    for yaw in (-40, -20, 0, 30, 45, 60, 90):
        c = math.radians(yaw - 90)
        ok = []
        for z in (0.016, 0.052, 0.10):
            q, pe, re = best("right", (x, y, z), frame((0, 0, -1), (math.cos(c), math.sin(c), 0)), seeds)
            ok.append(pe < 0.5 and re < 0.3)
        row.append("".join("o" if v else "." for v in ok))
    print(f"  ({x:.2f},{y:+.3f}) yaw -40 -20 0 30 45 60 90: " + "  ".join(row))
