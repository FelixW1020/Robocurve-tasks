"""Finer map: right hand level, pointing left (+y), closing vertically; joint room by x (rows) and y (columns)."""
import sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
R = F.frame((0, 1, 0), (0, 0, 1))
ys = (-0.11, -0.095, -0.08, -0.065, -0.05, -0.035, -0.02, -0.005, 0.01, 0.025, 0.04, 0.055)
for z in (0.14, 0.15, 0.165, 0.18):
    print(f"z {z*100:.1f} cm   y: " + " ".join(f"{y*100:+5.1f}" for y in ys))
    for x in (0.12, 0.15, 0.18, 0.21, 0.24, 0.27, 0.30, 0.33):
        cells = []
        for y in ys:
            r = F.reach("right", (x, y, z), R)
            cells.append(f"{r[2]:5.2f}" if F.ok(r, 0.04) else "   --")
        print(f"  x {x*100:4.1f}: " + " ".join(cells))
