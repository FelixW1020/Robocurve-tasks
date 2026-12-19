"""Gate 1 for the tube task: how high can a hand work, by attitude, and what a 4 in x 15.5 in carrier needs."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

atts = {
  "down":        F.frame((0, 0, -1), (0, 1, 0)),
  "level +x":    F.frame((1, 0, 0), (0, 1, 0)),
  "45 down +x":  F.frame((1, 0, -1), (0, 1, 0)),
  "level +x, fingers vertical": F.frame((1, 0, 0), (0, 0, 1)),
  "level -y (left arm inward)": F.frame((0, -1, 0), (0, 0, 1)),
  "up 45 +x":    F.frame((1, 0, 1), (0, 1, 0)),
}
print("highest tool-point height (cm) with joint room >= 0.08 rad; left arm; by x (cm) at y = +10")
for name, R in atts.items():
    row = []
    for x in (20, 30, 40, 50):
        top = None
        for z in range(60, 0, -2):
            r = F.reach("left", (x / 100, 0.10, z / 100), R)
            if F.ok(r):
                top = z; break
        row.append(top)
    print(f"  {name:32s}", row)

L, D = 0.3937, 0.1016   # 15.5 in long (fetched search summary of the maker's table), 4 in line
print("\ncarrier 39.4 cm long: upper end height when leaned at an angle, lower end resting at height h0")
for ang in (45, 60, 70, 80):
    print(f"  {ang} deg: upper end {100 * L * math.sin(math.radians(ang)):.1f} cm above the lower end")
print("gripper opening 9.39 cm against a 4 in (10.2 cm) line's carrier: cannot go round it")
for m in (0.5, 0.65, 0.8):
    W = m * 9.81
    print(f"  carrier+load {m} kg = {W:.1f} N; clamped by its ends needs N >= {W / (2 * 0.6):.1f} N per hand at mu 0.6, {W / (2 * 0.8):.1f} at 0.8")
