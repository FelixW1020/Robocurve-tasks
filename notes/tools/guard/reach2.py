import sys, math, numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
def lean_frame(L, sign=1.0):
    L = math.radians(L)
    return F.frame((math.sin(L), 0, -math.cos(L)), (sign*math.cos(L), 0, sign*math.sin(L)))
def cell(r): return f"{r[2]:.2f}" if (r[0] < 1 and r[1] < 1) else " -- "
print("LEFT top-down, closing along x (sign -1 = mirrored): room")
for sign in (1.0, -1.0):
    for L in (-10, 0, 10):
        for z in (0.04, 0.07, 0.10, 0.13):
            row = [f"x{x:.2f}:" + ",".join(cell(F.reach("left", (x, y, z), lean_frame(L, sign))) for y in (0.05, 0.09, 0.13, 0.17)) for x in (0.28, 0.32, 0.36, 0.40)]
            print(f" sign{sign:+.0f} lean{L:+d} z{z:.2f} " + " | ".join(row))
print("RIGHT pick of leaning guard: lean 10, closing along x")
for sign in (1.0, -1.0):
    for z in (0.045, 0.06, 0.09):
        row = [f"x{x:.2f}:" + ",".join(cell(F.reach("right", (x, y, z), lean_frame(10, sign))) for y in (-0.12, -0.06, -0.02, 0.02)) for x in (0.16, 0.19, 0.22, 0.25)]
        print(f" sign{sign:+.0f} z{z:.2f} " + " | ".join(row))
