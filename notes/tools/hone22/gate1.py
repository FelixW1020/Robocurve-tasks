"""Reach table for the honing plan: steel hand (left, level, pointing -y), knife hand (right, in line with the knife,
rolled 73 / 107 degrees) along the stroke, and both picks."""
import math, sys, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])

def show(tag, arm, p, R):
    r = F.reach(arm, p, R)
    print(f"  {tag:34s} {arm:5s} p={np.round(p,3)} err {r[0]:6.1f} mm {r[1]:5.1f} deg room {r[2]:.2f} {'OK' if F.ok(r) else '--'}")
    return r

if __name__ == "__main__":
    BASE_Z = 0.035           # scale + pad top above the table
    ROD, GRIP_UP = 0.259, 0.050
    for xs, ys in itertools.product((0.34, 0.38, 0.42), (-0.04, 0.0, 0.04)):
        print(f"steel at ({xs}, {ys})")
        zs = BASE_Z + ROD + 0.012 + GRIP_UP
        Rl = F.frame((0, -1, 0), (1, 0, 0))
        show("steel hold (left, -y)", "left", (xs, ys + 0.0, zs), Rl)
        for th, side in ((73, +1), (107, -1)):
            a = math.radians(th)
            # knife frame: x along +x; edge dir e0=-y rotated about x by th
            R0 = F.frame((1, 0, 0), (0, 0, 1))       # closing vertical, approach +x (knife flat, n = z)
            R = rx(a) @ R0
            y = ys + side * 0.03
            for tag, dx, z in (("start", -0.09, BASE_Z + 0.235 + 0.03), ("mid", -0.18, BASE_Z + 0.14 + 0.03), ("end", -0.27, BASE_Z + 0.045 + 0.03)):
                show(f"knife {th} {tag}", "right", (xs + dx, y, z), R)
    print("picks")
    for y in (-0.12, -0.06, 0.0):
        show("knife pick (right, +x)", "right", (0.13, y, 0.045), F.frame((1, 0, 0), (0, 0, 1)))
    for y in (0.04, 0.10, 0.16):
        show("steel pick (left, -y)", "left", (0.13, y, 0.06), F.frame((0, -1, 0), (0, 0, 1)))
        show("steel pick (left, -y) x.20", "left", (0.20, y, 0.06), F.frame((0, -1, 0), (0, 0, 1)))
