"""helm21 reach gate 1: can the hands get to the helmet-placing heights and under the chin?"""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def show(tag, arm, pts, R):
    row = []
    for p in pts:
        r = F.reach(arm, p, R)
        row.append("%s" % ("ok%.2f" % r[2] if F.ok(r, 0.05) else ("lim%.2f" % r[2] if r[0] < 1 and r[1] < 1 else "--   ")))
    print(f"{tag:34s}", " ".join(row))

# A1: one level hand pointing +x (optionally pitched down), closing along y, tool point at height z, x
for pitch in (0, 20, 40):
    a = math.radians(pitch)
    R = F.frame((math.cos(a), 0, -math.sin(a)), (0, 1, 0))
    for arm, y in (("left", 0.02), ("right", -0.02), ("right", 0.0)):
        for z in (0.22, 0.26, 0.30, 0.34):
            show(f"A1 {arm} pitch{pitch} y{y} z{z}", arm, [(x, y, z) for x in (0.16, 0.20, 0.24, 0.28, 0.32)], R)
