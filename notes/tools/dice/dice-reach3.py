"""Offline reach, the cup hand, quick: joint room for (a) the pitched grasp of the standing cup, (b) the level hand
that shakes and pours. Tip angle does not matter while joint 6 has room, so only tip 0 and 120 are tried.

    python dice-reach3.py left|right
"""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/dice")
import fastik as F
exec(open("/Users/felixwang1020/benchmark-tasks/notes/tools/dice/dice-reach2.py").read().split("arm = sys.argv")[0].split('import fastik as F')[1])
SEEDS = F.SEEDS[:6] if hasattr(F, "SEEDS") else None


def room(arm, p, app, pitch, tip):
    best = -1.0
    for R in hand(app, pitch, tip):
        r = F.reach(arm, p, R, seeds=SEEDS)
        if F.ok(r, 0.0):
            best = max(best, r[2])
    return best


arm = sys.argv[1] if len(sys.argv) > 1 else "left"
sy = 1 if arm == "left" else -1
pts = [(x, y) for x in (0.22, 0.27, 0.32, 0.37) for y in (-0.04, 0.04, 0.12, 0.20)]
print("columns (x, y): " + " ".join(f"({x:.2f},{sy*y:+.2f})" for x, y in pts))
for pitch, zs, tips in ((0, (0.16, 0.20, 0.24), (0, 120)), (20, (0.07, 0.10, 0.16, 0.20), (0, 120)), (35, (0.06, 0.08, 0.10), (0,)), (50, (0.06, 0.08, 0.10), (0,))):
    for app in (-45, 0, 45):
        for z in zs:
            for tip in tips:
                cells = [room(arm, (x, sy * y, z), app * sy, pitch, tip * (-sy)) for x, y in pts]
                print(f"pitch {pitch:2d} app {app*sy:+3d} z {z:.2f} tip {tip:3d}: " + " ".join(f"{c:5.2f}" if c >= 0 else "   . " for c in cells), flush=True)
