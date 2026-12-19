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
room = lambda q: float(np.minimum(q - ik.LOWER, ik.UPPER - q).min())
ysite, zs = 0.06, 0.10
for th in (15, 25):
    t = math.radians(th)
    n = np.array([0, math.cos(t), -math.sin(t)]); zt = np.array([0, -math.sin(t), -math.cos(t)])
    R = frame(zt, (-1, 0, 0)); E = np.array([X, ysite, zs]); qL = None
    for ins in (-0.04, 0.0, 0.012):
        g = E + n * ins - n * (0.0254 + 0.010 + 0.030)
        qL, pe, re = best("left", g, R, ([qL] if qL is not None else []) + seeds)
    for lean in (0, 25, 45, 60):
        a = math.radians(lean)
        za = np.array([0, math.sin(a), -math.cos(a)])          # fingertips toward +y (the site), body toward -y
        for ca in ((1, 0, 0), (-1, 0, 0)):
            Ra = frame(za, ca); row = []
            for yd in (0.08, 0.10, 0.12, 0.14, 0.16):
                skin = np.array([X, ysite - yd, zs - 0.005 - 0.08 * yd])       # forearm top falls toward the wrist
                pa = skin - za * 0.013 + np.array([0, 0, 0.004])
                qa, pe, re = best("right", pa, Ra, seeds)
                if pe < 2 and re < 1.5:
                    d = G.closest(G.arm_points("left", qL, grip=0.2), G.arm_points("right", qa, grip=0.0))
                    row.append(f"{yd*100:.0f}cm:{room(qa):.2f}/gap{d[0]*100:.1f}({d[1][:5]}-{d[2][:5]})")
                else:
                    row.append(f"{yd*100:.0f}cm:NO")
            print(f"th{th} lean{lean} cl{ca[0]:+d}: " + " ".join(row))
