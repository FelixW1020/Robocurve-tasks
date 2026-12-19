"""Left hold with the steel upright: approach direction and closing sign; then full stroke reach for phi 20..45 at chosen spots."""
import math, sys, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from gate2 import rot, good

if __name__ == "__main__":
    for zs in (0.30, 0.34):
        for ang in (-30, 0, 30, 60, 90, 120):
            a = math.radians(ang)
            ap = (math.sin(a), -math.cos(a), 0.0)
            for sgn in (1, -1):
                cl = (sgn * math.cos(a), sgn * math.sin(a), 0.0)
                R = F.frame(ap, cl)
                oks = []
                for xs, ys in itertools.product((0.30, 0.36, 0.42, 0.48), (0.05, 0.10, 0.15, 0.20)):
                    g, r = good("left", (xs, ys, zs), R)
                    if g: oks.append((xs, ys, round(r[2], 2)))
                print(f"  z {zs} approach {ang:3d} closing sign {sgn:2d}: {oks}")
