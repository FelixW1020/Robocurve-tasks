"""Gate 1: which hand orientations reach the joint zone, and how far the wrist rolls there."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
np.set_printoptions(precision=2, suppress=True)

def roll_range(arm, p, approach, closing0):
    """Range of roll about the approach axis reachable at p (degrees, list of ok angles)."""
    a = np.asarray(approach, float); a /= np.linalg.norm(a)
    c0 = np.asarray(closing0, float); c0 = c0 - a * (c0 @ a); c0 /= np.linalg.norm(c0)
    oks = []
    for deg in range(-180, 180, 15):
        t = math.radians(deg)
        c = c0 * math.cos(t) + np.cross(a, c0) * math.sin(t)
        r = F.reach(arm, p, F.frame(a, c))
        oks.append((deg, F.ok(r, 0.03), r[2]))
    return oks

def show(arm, p, approach, closing0, tag):
    oks = roll_range(arm, p, approach, closing0)
    s = "".join("#" if o else "." for _, o, _ in oks)
    print(f"{tag:34s} {arm:5s} p={np.array(p)}  roll -180..165 step 15: {s}")

for z in (0.10, 0.14, 0.18, 0.22):
    for x in (0.26, 0.32, 0.38):
        for y in (-0.10, 0.0):
            show("right", (x, y, z), (1, 0, 0), (0, 0, 1), f"R fwd-level z={z}")
print()
for z in (0.10, 0.14, 0.18):
    for x in (0.26, 0.32, 0.38):
        for y in (-0.10, 0.0, 0.08):
            show("right", (x, y, z), (0, 1, 0), (0, 0, 1), f"R left-level z={z}")
print()
for z in (0.10, 0.14, 0.18):
    for x in (0.26, 0.32, 0.38):
        for y in (0.10, 0.0, -0.05):
            show("left", (x, y, z), (0, -1, 0), (0, 0, 1), f"L right-level z={z}")
            show("left", (x, y, z), (1, 0, 0), (0, 0, 1), f"L fwd-level z={z}")
print()
# hand-down both arms at a few heights, yaw sweep
for z in (0.10, 0.14, 0.18, 0.22):
    for x in (0.28, 0.34, 0.40):
        for y in (-0.08, 0.0, 0.08):
            show("right", (x, y, z), (0, 0, -1), (1, 0, 0), f"R down z={z}")
            show("left", (x, y, z), (0, 0, -1), (1, 0, 0), f"L down z={z}")
