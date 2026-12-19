"""Reduced reach table (left arm; the right is its mirror image)."""
import math, sys, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from gate1 import R_inline, L, PAVE
SEEDS = F.SEEDS[:6]
def best(lip, pitch, yaws, vc):
    out = None
    for yw in yaws:
        R, d = R_inline(math.radians(yw), math.radians(pitch), vc)
        p = np.asarray(lip) - L * d
        r = F.reach("left", p, R, seeds=SEEDS)
        if F.ok(r) and (out is None or r[2] > out[1][2]):
            out = (yw, r, p)
    return out
X0 = float(sys.argv[1]); H = float(sys.argv[2])
for vc in (True, False):
    print("closing", "vertical" if vc else "horizontal", flush=True)
    for cx, cy in itertools.product((X0 + 0.05, X0 + 0.20, X0 + 0.35), (0.05, 0.20, 0.35)):
        row = []
        for pitch in (0, 20):
            b = best((cx, cy, PAVE + H), pitch, (-60, -30, 0, 30, 60), vc)
            row.append("--" if b is None else f"yaw {b[0]:4d} room {b[1][2]:.2f} tool ({b[2][0]:.2f},{b[2][1]:.2f})")
        print(f"  lip ({cx:.2f},{cy:+.2f}) level: {row[0]:40s} tipped 20: {row[1]}", flush=True)
print("pick (hand pointing +x, handle toward the robot, y = 0)")
for xh, z in itertools.product((0.08, 0.12, 0.16, 0.20, 0.25), (0.12, 0.16, 0.20)):
    for vc in (True, False):
        R, d = R_inline(0.0, 0.0, vc)
        r = F.reach("left", (xh, 0.0, z), R, seeds=SEEDS)
        print(f"  handle ({xh:.2f},0,{z:.2f}) closing {'vert' if vc else 'horz'}: err {r[0]:5.1f} mm room {r[2]:.2f} {'OK' if F.ok(r) else '--'}", flush=True)
