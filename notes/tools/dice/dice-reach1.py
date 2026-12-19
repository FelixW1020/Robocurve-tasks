"""Offline reach for the dice-cup task. Positions in m from the arm-base midpoint, heights above the table.
1. hand straight down (picking a die, and dropping it into a 10 cm cup): room at z 0.0145 and 0.125
2. hand level, holding the cup by its side: for each approach direction, room standing (roll 0), and tipped
   by rolling about the approach axis (the pour).
"""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F


def rz(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def rot_about(axis, a):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * (k @ k)


def cell(r, room=0.05):
    return f"{r[2]:.2f}" if F.ok(r, room) else " .  "


what = sys.argv[1] if len(sys.argv) > 1 else "down"
if what == "down":
    down = F.frame((0, 0, -1), (0, 1, 0))
    for arm in ("right", "left"):
        sy = -1 if arm == "right" else 1
        for z in (0.0145, 0.125, 0.14):
            print(f"-- {arm} hand down, tool point {1000*z:.1f} mm up; best room over closing yaws; rows x, cols y")
            ys = [sy * v for v in (-0.05, 0.0, 0.05, 0.10, 0.15, 0.20, 0.25)]
            print("        " + " ".join(f"{y:+.2f}" for y in ys))
            for x in (0.18, 0.22, 0.26, 0.30, 0.34, 0.38, 0.42):
                row = []
                for y in ys:
                    best = max((F.reach(arm, (x, y, z), rz(math.radians(yaw)) @ down) for yaw in (0, 45, 90, 135)), key=lambda r: r[2] if F.ok(r, 0.0) else -1)
                    row.append(cell(best))
                print(f"x {x:.2f}  " + "  ".join(row))
else:
    # level hand: approach direction at angle `app` from +x (deg, anticlockwise); closing axis horizontal
    for arm in ("left", "right"):
        sy = -1 if arm == "right" else 1
        for (x, y) in ((0.26, sy * 0.06), (0.30, sy * 0.10), (0.34, sy * 0.06), (0.30, sy * 0.00), (0.26, sy * 0.14)):
            for z in (0.055, 0.20):
                print(f"-- {arm} level at x {x:.2f} y {y:+.2f} z {z:.3f}: rows approach deg, cols roll deg about the approach axis")
                rolls = (-135, -120, -90, -45, 0, 45, 90, 120, 135)
                print("       " + " ".join(f"{r:+5d}" for r in rolls))
                for app in (-90, -60, -30, 0, 30, 60, 90):
                    a = math.radians(app)
                    d = np.array([math.cos(a), math.sin(a), 0.0])
                    base = F.frame(d, np.cross((0, 0, 1), d))
                    row = []
                    for roll in rolls:
                        R = rot_about(d, math.radians(roll)) @ base
                        row.append(cell(F.reach(arm, (x, y, z), R)))
                    print(f"{app:+4d}   " + "  ".join(row))
