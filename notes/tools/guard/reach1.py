import sys, math, numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
def lean_frame(L, sign=1.0):
    L = math.radians(L)
    return F.frame((math.sin(L), 0, -math.cos(L)), (sign*math.cos(L), 0, sign*math.sin(L)))
print("RIGHT hand, face pinch of a flat guard: lean L, closing ~vertical. cell = room(rad) or '--'")
for L in (70, 80, 85, 90):
    for sign in (1.0, -1.0):
        print(f"lean {L} sign {sign:+.0f}")
        for z in (0.05, 0.08, 0.11):
            row = []
            for x in (0.20, 0.25, 0.30, 0.35, 0.40):
                cells = []
                for y in (-0.20, -0.10, -0.03, 0.04):
                    r = F.reach("right", (x, y, z), lean_frame(L, sign))
                    cells.append(f"{r[2]:.2f}" if (r[0] < 1 and r[1] < 1) else " -- ")
                row.append(f"x{x:.2f}:" + ",".join(cells))
            print(f"  z{z:.2f} " + " | ".join(row))
