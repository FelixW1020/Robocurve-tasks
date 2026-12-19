"""Can a hand hold a cassette by its 4 cm depth under a pole-mounted pump? (offline reach check, 18 Nov 2026)

The cassette sits under the pump's bottom (taken 10 cm above the table so an opened cassette clears the table).
Its length (about the pump's 10.2 cm width) is over the gripper's 9.39 cm opening and its top is the mating face,
so the only pinch is across its depth: fingers along the pump's width, coming from the latch side.
lean = angle of the fingers from straight down (90 = level, over 90 = pointing up).
Case A: pump's width along x (latch side toward the robot), fingers point +x.  Case B: width along y, fingers point
toward the table's centre line from the arm's own side.
"""
import math, sys
import numpy as np
sys.path.insert(0, __file__.rsplit("/", 2)[0])
from fastik import reach, frame, ok

def best(arm, a, c, pts):
    n = good = 0; room = -1.0
    for p in pts:
        r = reach(arm, p, frame(a, c)); n += 1
        if ok(r, room=0.05):
            good += 1; room = max(room, r[2])
    return good, n, room

if __name__ == "__main__":
    for z in (0.055, 0.085):
        print(f"tool point {100*z:.1f} cm above the table")
        for lean in (60, 75, 90, 100, 110, 125):
            L = math.radians(lean)
            ptsA = [(x, y, z) for x in (0.18, 0.22, 0.26, 0.30) for y in (-0.20, -0.12, -0.05, 0.0)]
            gA = best("right", (math.sin(L), 0, -math.cos(L)), (0, -1, 0), ptsA)
            ptsB = [(x, y, z) for x in (0.20, 0.26, 0.32) for y in (-0.16, -0.10, -0.05)]
            gB = best("right", (0, math.sin(L), -math.cos(L)), (1, 0, 0), ptsB)
            gB2 = best("right", (0, math.sin(L), -math.cos(L)), (-1, 0, 0), ptsB)
            print(f"  lean {lean:3d}: A {gA[0]:2d}/{gA[1]} (room {gA[2]:.2f})   B {max(gB[0], gB2[0]):2d}/{gB[1]} (room {max(gB[2], gB2[2]):.2f})")
