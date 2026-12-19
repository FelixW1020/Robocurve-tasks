"""Offline reach, the cup hand. The hand approaches along a direction `app` degrees from +x (anticlockwise seen from
above), pitched `pitch` degrees below level, closing axis horizontal; then it is rolled `tip` degrees about its own
approach axis (the pour: + tips the cup's mouth toward the robot's right for app 0). Each cell: joint room (rad), the
better of the two equivalent ways round the hand can be; '.' when out of reach.

    python dice-reach2.py left|right
"""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F


def rot_about(axis, a):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * (k @ k)


def hand(app, pitch, tip):
    a, p = math.radians(app), math.radians(pitch)
    d = np.array([math.cos(a) * math.cos(p), math.sin(a) * math.cos(p), -math.sin(p)])
    closing = np.array([-math.sin(a), math.cos(a), 0.0])
    base = F.frame(d, closing)
    return [rot_about(d, math.radians(tip + flip)) @ base for flip in (0.0, 180.0)]


def room(arm, p, app, pitch, tip):
    best = -1.0
    for R in hand(app, pitch, tip):
        r = F.reach(arm, p, R)
        if F.ok(r, 0.0):
            best = max(best, r[2])
    return best


arm = sys.argv[1] if len(sys.argv) > 1 else "left"
sy = 1 if arm == "left" else -1
tips = (-120, -105, -90, -45, 0, 45, 90, 105, 120)
for pitch in (0, 20, 35, 50):
    for app in (-30, 0, 30):
        for (x, y) in ((0.24, 0.16), (0.24, 0.08), (0.30, 0.06), (0.30, 0.14), (0.34, 0.02)):
            for z in (0.06, 0.085, 0.11, 0.15, 0.20):
                cells = [room(arm, (x, sy * y, z), app * sy, pitch, t) for t in tips]
                if max(cells) < 0:
                    continue
                print(f"pitch {pitch:2d} app {app*sy:+3d} x {x:.2f} y {sy*y:+.2f} z {z:.3f}: " + " ".join(f"{c:5.2f}" if c >= 0 else "   . " for c in cells))
print("tips: " + " ".join(f"{t:+5d}" for t in tips))
