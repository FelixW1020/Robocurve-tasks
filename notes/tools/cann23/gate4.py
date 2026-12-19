"""cann23 gate 4: slider pinch on the board (hand pitched, closing across y) and the wrap with the hand turned 55 deg in."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def st(arm, p, R):
    r = F.reach(arm, p, R)
    return ("ok%.2f" % r[2]) if F.ok(r, 0.05) else ("lim%.2f" % r[2] if r[0] < 1 and r[1] < 1 else "--    ")

print("slider pinch: pointing +x pitched down, closing across y")
for arm in ("left", "right"):
    for cy in (1, -1):
        for pitch in (20, 35, 45, 60, 75):
            a = math.radians(pitch)
            R = F.frame((math.cos(a), 0, -math.sin(a)), (0, cy, 0))
            row = " ".join(st(arm, p, R) for p in ((0.210, 0.0, 0.053), (0.215, 0.0, 0.09), (0.245, 0.0, 0.10), (0.268, 0.0, 0.100), (0.20, 0.0, 0.16)))
            if "ok" in row:
                print(f" {arm:5s} close y{cy:2d} pitch{pitch}  board/up/mid/chin/back: {row}")

def aimed(pitch, yaw, sign):
    a, b = math.radians(pitch), math.radians(yaw)
    ap = np.array((math.cos(a) * math.cos(b), -sign * math.cos(a) * math.sin(b), -math.sin(a)))
    return F.frame(ap, (-sign * math.sin(a), 0.0, -sign * math.cos(a)))

print("wrap with yaw 55")
WP = {"w2": (0.350, 0.150, 0.250), "w3": (0.390, 0.085, 0.250), "w4": (0.387, 0.083, 0.203), "w4lo": (0.387, 0.083, 0.185), "out": (0.392, 0.145, 0.20)}
for pitch in (10, 15, 20, 25):
    for yaw in (50, 55, 60):
        print(f" pitch{pitch} yaw{yaw} ", " ".join(f"{k}:{st('left', p, aimed(pitch, yaw, 1))}/{st('right', (p[0], -p[1], p[2]), aimed(pitch, yaw, -1))}" for k, p in WP.items()))
