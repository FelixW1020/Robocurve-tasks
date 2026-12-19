"""Reach table for the salting plan: in-line hand on the scoop's handle (pads above and below it), scoop level or
tipped lip-down, lip over each cell of the hand's own paver; and the pick from the rest."""
import math, sys, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
L = 0.152          # lip ahead of the tool point (grip at the middle of the 6.2 cm handle)
PAVE = 0.045
def R_inline(yaw, pitch, vertical_closing=True):
    d = np.array([math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), -math.sin(pitch)])
    side = np.array([-math.sin(yaw), math.cos(yaw), 0.0])
    up = np.cross(d, side) * -1
    return F.frame(d, up if vertical_closing else side), d
def best(arm, lip, pitch, yaws, vc=True):
    out = None
    for yw in yaws:
        R, d = R_inline(math.radians(yw), math.radians(pitch), vc)
        p = np.asarray(lip) - L * d
        r = F.reach(arm, p, R)
        if F.ok(r) and (out is None or r[2] > out[1][2]):
            out = (yw, r, p)
    return out
if __name__ == "__main__":
    X0 = float(sys.argv[1]) if len(sys.argv) > 1 else 0.18
    print("walk x", X0, "to", X0 + 0.40)
    for vc in (True, False):
        print("closing", "vertical" if vc else "horizontal")
        for arm, sgn in (("left", 1), ("right", -1)):
            for cx, cy in itertools.product((X0 + 0.04, X0 + 0.10, X0 + 0.20, X0 + 0.30, X0 + 0.36), (0.04, 0.10, 0.20, 0.30, 0.36)):
                row = []
                for pitch in (0, 20):
                    b = best(arm, (cx, sgn * cy, PAVE + 0.09), pitch, range(-90, 91, 15), vc)
                    row.append("--" if b is None else f"yaw {b[0]:4d} room {b[1][2]:.2f}")
                print(f"  {arm:5s} lip ({cx:.2f},{sgn*cy:+.2f}) level: {row[0]:22s} tipped 20: {row[1]}")
    print("pick at the rest (handle toward the robot, hand pointing +x)")
    for xh, yh, z in itertools.product((0.08, 0.12, 0.16, 0.20, 0.25), (0.0,), (0.10, 0.15, 0.20)):
        for vc in (True, False):
            R, d = R_inline(0.0, 0.0, vc)
            for arm in ("left", "right"):
                r = F.reach(arm, (xh, yh, z), R)
                print(f"  {arm:5s} handle ({xh:.2f},{yh:+.2f},{z:.2f}) closing {'vert' if vc else 'horz'}: err {r[0]:5.1f} mm room {r[2]:.2f} {'OK' if F.ok(r) else '--'}")
