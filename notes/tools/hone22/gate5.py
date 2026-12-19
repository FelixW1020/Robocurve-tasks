"""Where can each hand take its tool lying flat with its handle over a board edge? (tool point 5 cm above the table)"""
import math, sys, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def table(arm, ap, cl, z, xs, ys):
    R = F.frame(ap, cl)
    for x in xs:
        row = []
        for y in ys:
            r = F.reach(arm, (x, y, z), R)
            row.append(f"{r[2]:4.2f}" if F.ok(r, 0.05) else " -- ")
        print(f"   x {x:.2f}: " + " ".join(row))

if __name__ == "__main__":
    for phi in (20, 30):
        f = math.radians(phi); d = (math.cos(f), math.sin(f), 0.0)
        for c in (1, -1):
            for z in (0.045, 0.07):
                print(f"RIGHT knife pick, phi {phi}, closing {'up' if c > 0 else 'down'}, z {z}; y = -0.30..0.10")
                table("right", d, (0, 0, c), z, (0.10, 0.14, 0.18, 0.22, 0.26, 0.30), (-0.30, -0.25, -0.20, -0.15, -0.10, -0.05, 0.0, 0.05, 0.10))
    for la in (15, 30):
        a = math.radians(la); ap = (math.sin(a), -math.cos(a), 0.0)
        for c in (1, -1):
            for z in (0.045, 0.07):
                print(f"LEFT steel pick, approach {la}, closing {'up' if c > 0 else 'down'}, z {z}; y = 0.0..0.35")
                table("left", ap, (0, 0, c), z, (0.10, 0.14, 0.18, 0.22, 0.26, 0.30, 0.36), (0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35))
