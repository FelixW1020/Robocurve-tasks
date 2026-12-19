"""Can either arm hold the dice cup mouth-down on the table (the liar's-dice roll)? The cup was taken standing, by its
side: closing axis level, the hand's approach pitched `grasp` degrees below level. Mouth-down, that same hold has the
approach pitched `grasp` degrees ABOVE level and the hand rolled half a turn about it; the only freedom left is the
direction the hand comes from (`yaw`). Tool point 17 mm from the cup's middle toward its mouth, so 3.4 cm above the
table when the cup stands on its rim. Prints the joint room of every reachable pose, and how far joint 6 would be
outside its range otherwise (best case).
"""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F


def rot_about(axis, a):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * (k @ k)


def hold(yaw, pitch, roll):
    a, p = math.radians(yaw), math.radians(pitch)
    d = np.array([math.cos(a) * math.cos(p), math.sin(a) * math.cos(p), -math.sin(p)])
    return rot_about(d, math.radians(roll)) @ F.frame(d, np.array([-math.sin(a), math.cos(a), 0.0]))


found = 0
for arm in ("left", "right"):
    sy = 1 if arm == "left" else -1
    for grasp in (0, 20, 35, 50):
        # which way round is the standing grasp reachable? (that fixes which half turn is "mouth down")
        for x, y in ((0.24, 0.10), (0.30, 0.06), (0.30, 0.16), (0.36, 0.0)):
            up = {r: F.reach(arm, (x, sy * y, 0.068 if grasp else 0.20), hold(0, grasp, r), seeds=F.SEEDS[:6]) for r in (0, 180)}
            ok_up = [r for r in up if F.ok(up[r], 0.0)]
            for r0 in ok_up:
                for z in (0.034, 0.06, 0.10, 0.16, 0.22):
                    for yaw in range(0, 360, 30):
                        rr = F.reach(arm, (x, sy * y, z), hold(yaw, -grasp, r0 + 180), seeds=F.SEEDS[:6])
                        if F.ok(rr, 0.0):
                            found += 1
                            print(f"{arm} grasp pitch {grasp} at ({x},{sy*y:+.2f}) inverted at z {z} yaw {yaw}: room {rr[2]:.2f}")
print("inverted poses reachable:", found)
