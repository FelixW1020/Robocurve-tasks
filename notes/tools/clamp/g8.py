import numpy as np
from g4 import F, A, UP
from g6 import ok
X, Y, Z = np.eye(3)
for z in (0.07, 0.085, 0.10, 0.12):
    print(f"R level pointing left, fingers above/below, tool point {z} above the table (rows x; columns y -0.12, -0.08, -0.04, 0, 0.04)")
    for x in (0.16, 0.21, 0.26, 0.31, 0.36, 0.41, 0.46):
        print(f"  x={x:.2f} " + " ".join("ok" if ok("right", (x, y, z), F.frame(Y, UP)) is not None else " ." for y in (-0.12, -0.08, -0.04, 0.0, 0.04)), flush=True)
