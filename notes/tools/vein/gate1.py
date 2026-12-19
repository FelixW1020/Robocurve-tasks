"""Vein task, offline gate: reach, joint room and arm-to-arm clearance for the needle hand (left) and anchor hand (right)."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/foot")
import fastik as F
from ikh import frame, best, seeds
from yam_arena import ik
import armgeo as G

X = 0.25
def run(ysite, zs, label):
    print(f"== {label}: site y {ysite}, skin z {zs}")
    for th in (10, 15, 20, 25, 30):
        t = math.radians(th)
        n = np.array([0, math.cos(t), -math.sin(t)])
        zt = np.array([0, -math.sin(t), -math.cos(t)])
        R = frame(zt, (1, 0, 0))
        E = np.array([X, ysite, zs])
        row = []
        qL = None
        for ins in (-0.04, 0.0, 0.012):
            tip = E + n * ins
            g = tip - n * (0.0254 + 0.010 + 0.030)       # grip centre on the holder's axis
            q, pe, re = best("left", g, R, ([qL] if qL is not None else []) + seeds)
            qL = q
            room = float(np.minimum(q - ik.LOWER, ik.UPPER - q).min())
            row.append(f"ins {ins*1000:+.0f}mm: {'ok' if pe < 2 and re < 1.5 else 'NO'} room {room:.2f} g=({g[1]*100:.1f},{g[2]*100:.1f})")
        # anchor: right hand straight down, closed, fingertip on the skin at yd below the site
        for yd in (0.08, 0.11, 0.14):
            for clos in ((1, 0, 0), (0, 1, 0)):
                Ra = frame((0, 0, -1), clos)
                pa = np.array([X, ysite - yd, zs - 0.004 + 0.013])   # pad tips 13 mm past the tool point
                qa, pe, re = best("right", pa, Ra, seeds)
                rooma = float(np.minimum(qa - ik.LOWER, ik.UPPER - qa).min())
                d = G.closest(G.arm_points("left", qL, grip=0.2), G.arm_points("right", qa, grip=0.0))
                row.append(f"anchor {yd*100:.0f}cm clos{'x' if clos[0] else 'y'}: {'ok' if pe < 2 and re < 1.5 else 'NO'} room {rooma:.2f} gap {d[0]*100:.1f}cm {d[1]}-{d[2]}")
        print(f"theta {th}: " + " | ".join(row))
run(0.06, 0.10, "arm along y, shoulder left")
run(0.10, 0.10, "site further left")
# pick pose: holder level in a rest on the left
for (x, y, z) in ((0.30, 0.24, 0.06), (0.36, 0.20, 0.06), (0.25, 0.30, 0.06)):
    R = frame((0, 0, -1), (1, 0, 0))
    q, pe, re = best("left", np.array([x, y, z]), R, seeds)
    print(f"pick at ({x},{y},{z}): {'ok' if pe<2 and re<1.5 else 'NO'} room {float(np.minimum(q-ik.LOWER, ik.UPPER-q).min()):.2f}")
