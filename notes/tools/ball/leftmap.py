"""Joint room (deg) of the left hand over the table for a few orientations; and of the right hand for its jobs."""
import math, os, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
def lean_frame(phi, lean):
    h = np.array([math.cos(phi), math.sin(phi), 0.0]); side = np.array([-math.sin(phi), math.cos(phi), 0.0])
    a = math.radians(lean)
    return F.frame(-np.array([0, 0, 1.0]) * math.cos(a) + h * math.sin(a), side)
def room(arm, p, R):
    best = -1.0
    for Rr in (R, R @ np.diag([-1.0, -1.0, 1.0])):
        pe, re, rm, q = F.reach(arm, p, Rr)
        if pe < 1.0 and re < 1.0: best = max(best, math.degrees(rm))
    return best
xs = (0.16, 0.24, 0.32, 0.40)
ys = (-0.12, -0.04, 0.04, 0.12, 0.20, 0.28)
for arm, tag, phi, lean, z in (("left", "level, pointing right", -90, 90, 0.227), ("left", "level, pointing right and away", -60, 90, 0.227),
                               ("left", "lean 45 pointing right", -90, 45, 0.12), ("left", "lean 30 pointing right", -90, 30, 0.10),
                               ("left", "lean 30 pointing away", 0, 30, 0.10), ("left", "straight down, closing along y", 0, 0, 0.10),
                               ("left", "straight down, closing along x", -90, 0, 0.10), ("left", "lean 60 pointing right", -90, 60, 0.16)):
    print(f"{arm}: {tag} at z {z}   (columns y = {ys})")
    for x in xs:
        print(f"   x {x:.2f}: " + " ".join(f"{room(arm, (x, y, z), lean_frame(math.radians(phi), lean)):6.1f}" for y in ys), flush=True)
