"""Left low picks that keep every link above the table: approach direction x closing, over a grid (tool point 6.7 cm up)."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as A

def clear(arm, q):
    pts = A.arm_points(arm, q, grip=0.5, skip=("link1",))
    return min(float(p[:, 2].min()) for p in pts.values()) - F.TOP

if __name__ == "__main__":
    z = 0.0675
    for ang in (0, 20, 45, 70, 90, 120, 180):
        a = math.radians(ang); ap = (math.sin(a), -math.cos(a), 0.0)
        for c in (1, -1):
            print(f"approach {ang} (from -y toward +x), closing {'up' if c > 0 else 'down'}: least link height (cm) where reachable; y = 0.10..0.60")
            for x in (0.12, 0.18, 0.24, 0.30, 0.36):
                row = []
                for y in (0.10, 0.20, 0.30, 0.40, 0.50, 0.60):
                    sols = F.reach("left", (x, y, z), F.frame(ap, (0, 0, c)), all_=True)
                    best = max([clear("left", s[3]) for s in sols if s[2] > 0.05], default=None)
                    row.append("  -- " if best is None else f"{100*best:5.1f}")
                print(f"   x {x:.2f}: " + " ".join(row))
