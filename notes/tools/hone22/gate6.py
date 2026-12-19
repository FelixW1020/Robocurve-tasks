"""In-line (sword) pick reach against height, right hand; and left side-pick against height."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from gate5 import table

if __name__ == "__main__":
    for phi in (20, 35):
        f = math.radians(phi); d = (math.cos(f), math.sin(f), 0.0)
        for z in (0.09, 0.11, 0.13):
            print(f"RIGHT in-line, phi {phi}, closing up, z {z}; y = -0.30..0.10")
            table("right", d, (0, 0, 1), z, (0.10, 0.14, 0.18, 0.22, 0.26), (-0.30, -0.25, -0.20, -0.15, -0.10, -0.05, 0.0, 0.05, 0.10))
    for la in (20,):
        a = math.radians(la); ap = (math.sin(a), -math.cos(a), 0.0)
        for z in (0.09, 0.11, 0.13):
            print(f"LEFT side pick, approach {la}, closing down, z {z}; y = 0.0..0.35")
            table("left", ap, (0, 0, -1), z, (0.10, 0.14, 0.18, 0.22, 0.26, 0.30, 0.36), (0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35))
