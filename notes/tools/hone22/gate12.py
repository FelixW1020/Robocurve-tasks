"""Left pick beside the board's left edge: hand pointing forward (and a little either way), fine grid."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
from gate11 import clear

if __name__ == "__main__":
    for z in (0.0675, 0.11):
        for ang in (75, 90, 105):
            a = math.radians(ang); ap = (math.sin(a), -math.cos(a), 0.0)
            for c in (1, -1):
                print(f"z {z} approach {ang}, closing {'up' if c > 0 else 'down'}: least link height (cm) / room; y = 0.45..0.65")
                for x in (0.22, 0.26, 0.30, 0.34, 0.38, 0.42):
                    row = []
                    for y in (0.45, 0.50, 0.55, 0.60, 0.65):
                        sols = [s for s in F.reach("left", (x, y, z), F.frame(ap, (0, 0, c)), all_=True) if s[2] > 0.05]
                        if not sols: row.append("    --    "); continue
                        b = max(sols, key=lambda s: clear("left", s[3]))
                        row.append(f"{100*clear('left', b[3]):4.1f}/{b[2]:.2f}")
                    print(f"   x {x:.2f}: " + " ".join(row))
