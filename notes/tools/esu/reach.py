"""Reach map for the pencil task: top-down hand, closing axis swept round the vertical."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from yam_arena.constants import READY

def frame(approach, closing):
    z = np.asarray(approach, float) / np.linalg.norm(approach)
    x = np.asarray(closing, float); x = x - z * (x @ z); x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])

def best(arm, p, R, seeds):
    out = None
    for s in seeds:
        q, pe, re = F.solve(arm, p, R, s, iters=200)
        if out is None or pe + 0.3 * re < out[1] + 0.3 * out[2]:
            out = (q, pe, re)
    return out

if __name__ == "__main__":
    arm = sys.argv[1] if len(sys.argv) > 1 else "right"
    z = float(sys.argv[2]) if len(sys.argv) > 2 else 0.016
    seeds = [np.array(READY, float)]
    for q6 in (-2.0, -1.0, 1.0, 2.0):
        s = np.array(READY, float); s[5] = q6; seeds.append(s)
    print("joint limits deg:", np.degrees(F.LOWER).round(0), np.degrees(F.UPPER).round(0))
    ys = (-0.30, -0.20, -0.10, 0.0, 0.10) if arm == "right" else (0.30, 0.20, 0.10, 0.0, -0.10)
    for x in (0.15, 0.25, 0.35, 0.45):
        for y in ys:
            row = []
            for deg in range(-180, 180, 30):
                c = (math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0.0)
                q, pe, re = best(arm, (x, y, z), frame((0, 0, -1), c), seeds)
                row.append("ok " if pe < 1.0 and re < 0.5 else " . ")
            print(f"{arm} x {x:.2f} y {y:+.2f}: " + "".join(row))
    print("columns: closing axis at " + " ".join(str(d) for d in range(-180, 180, 30)) + " deg from +x")
