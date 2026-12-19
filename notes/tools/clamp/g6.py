"""Reach maps (one orientation each) to lay the scene out."""
import sys, math
import numpy as np
from g4 import F, A, D, UP, sols, low
X, Y, Z = np.eye(3)
def ok(arm, p, R):
    for s in F.SEEDS:
        q, pe, re = F.solve(arm, p, R, s, iters=80)
        if pe < 1.0 and re < 1.0 and float(np.minimum(q - F.LOWER, F.UPPER - q).min()) >= 0.03:
            return q
    return None
def grid(tag, arm, R, z, xs, ys, grip=0.3):
    print(f"\n{tag} ({arm}), tool point {z:.3f} above the table; rows x, columns y {ys[0]:+.2f}..{ys[-1]:+.2f}; number = lowest point of the arm above the table (cm), . = out of reach")
    for x in xs:
        row = ""
        for y in ys:
            q = ok(arm, (x, y, z), R)
            row += "  . " if q is None else f"{100 * low(arm, q, grip):4.0f}"
        print(f"  x={x:.2f} {row}", flush=True)
if __name__ == "__main__":
  ys = [round(v, 2) for v in np.arange(-0.20, 0.121, 0.04)]
  xs = [round(v, 2) for v in np.arange(0.16, 0.461, 0.05)]
  grid("R level, pointing left, fingers above/below", "right", F.frame(Y, UP), 0.20, xs, ys)
  grid("R level, pointing left, fingers above/below", "right", F.frame(Y, UP), 0.14, xs, ys)
  grid("R level, pointing forward, fingers side by side", "right", F.frame(X, np.cross(X, UP)), 0.20, xs, ys)
  grid("R down, closing along y", "right", F.frame(-Z, -Y), 0.15, xs, ys)
  grid("R down, closing along y", "right", F.frame(-Z, -Y), 0.04, xs, ys)
  ysl = [round(v, 2) for v in np.arange(-0.12, 0.261, 0.04)]
  grid("L level, pointing right, fingers above/below", "left", F.frame(-Y, UP), 0.13, xs, ysl, 0.42)
  grid("L level, pointing right, fingers above/below", "left", F.frame(-Y, UP), 0.08, xs, ysl, 0.42)
