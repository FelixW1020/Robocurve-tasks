"""Which closing directions can a straight-down hand take? yaw = angle of the closing axis from +y (deg)."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
def rz(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
down = F.frame((0, 0, -1), (0, 1, 0))
print("limits", np.round(F.LOWER, 2), np.round(F.UPPER, 2))
for arm in ("right", "left"):
    sy = -1 if arm == "right" else 1
    for (x, y) in ((0.26, 0.10), (0.32, 0.10), (0.38, 0.10), (0.30, 0.02), (0.36, 0.18)):
        for z in (0.02, 0.10, 0.16):
            cells = []
            for yaw in range(-180, 180, 15):
                r = F.reach(arm, (x, sy * y, z), rz(math.radians(yaw)) @ down)
                cells.append(f"{r[2]:.1f}" if F.ok(r, 0.05) else " . ")
            print(f"{arm:5s} x{x:.2f} y{sy*y:+.2f} z{z:.2f}: " + " ".join(cells))
print("yaw columns:", " ".join(f"{a:+d}" for a in range(-180, 180, 15)))
