"""Right in-line pick with the knife lying across (pointing left): phi 60..120, low heights."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from gate5 import table

if __name__ == "__main__":
    for phi in (60, 75, 90, 110):
        f = math.radians(phi); d = (math.cos(f), math.sin(f), 0.0)
        for c in (1, -1):
            print(f"RIGHT in-line, phi {phi}, closing {'up' if c>0 else 'down'}, z 0.05; y = -0.35..0.05")
            table("right", d, (0, 0, c), 0.05, (0.14, 0.20, 0.26, 0.32, 0.38, 0.44), (-0.35, -0.30, -0.25, -0.20, -0.15, -0.10, -0.05, 0.0, 0.05))
