"""Which grasp of a hanging buckle half leaves joint room both at the grasp and under the chin?"""
import os, sys, math, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog"); sys.path.insert(0, ".")
os.environ["HELM_RIG"] = "probe"
from yam_arena import task_file
import fastik as F, armgeo as G
T = task_file.load("task.py").module
import helmkit as K, demo as D
hang = K.hang_frame()
sp, sq = T.helmet_start()
HEADW = K.head_points() + T.head_pos()
def tbl(p): return (p[0], p[1], p[2] - T.TOP)
res = {}
for arm, side, kind in (("left", 1.0, "socket"), ("right", -1.0, "plug")):
    _, halves = K.strap_start(sp + K.divider(side))
    hold = np.array([-0.008, 0, 0]) if kind == 'socket' else np.array([-0.003, 0, 0])
    pos = halves[kind][0] + hang @ hold
    for lean, tilt, sgn in itertools.product((15, 20, 25, 30), (5, 10, 15), (-1,)):
        a = math.radians(lean)
        rt = D.frame((math.cos(a), 0.0, -math.sin(a)), (0.0, sgn, 0.0))
        w = np.array([math.cos(math.radians(tilt)), 0.0, -math.sin(math.radians(tilt))])
        x = np.array([0.0, 1.0, 0.0]) if kind == "plug" else np.array([0.0, -1.0, 0.0])
        Rm = np.column_stack([x, w, np.cross(x, w)]) @ (hang.T @ rt)
        c = T.head_pos() + np.array([-0.078, 0.0, K.RISE + K.CHIN[1] - 0.018])
        Rh = np.column_stack([x, w, np.cross(x, w)])
        pm = c + np.array([0.0, (K.MATE / 2) * (1 if kind == "socket" else -1), 0.0]) + Rh @ hold
        g = F.reach(arm, tbl(pos), rt); m = F.reach(arm, tbl(pm), Rm)
        if not (F.ok(g, 0.10) and F.ok(m, 0.10)): continue
        # is there a mate solution near the grasp solution?
        qm, pe, re = F.solve(arm, tbl(pm), Rm, g[3])
        near = pe < 1 and re < 1
        roomn = float(np.minimum(qm - F.LOWER, F.UPPER - qm).min()) if near else -1
        d = Rm[:, 2]
        res[(arm, lean, tilt, sgn)] = (g[3], qm if near else m[3], Rm)
        print(f"{arm} lean{lean} tilt{tilt} sgn{sgn:+d}: room grasp {g[2]:.2f} mate {m[2]:.2f}; mate from the grasp's seed: {'room %.2f' % roomn if near else 'no'}; mate hand az {math.degrees(math.atan2(d[1], d[0])):.0f} el {math.degrees(math.asin(d[2])):.0f}")
print("pairs at the mate pose: arm-arm and head gaps")
for (kl, vl), (kr, vr) in itertools.product([(k, v) for k, v in res.items() if k[0] == "left"], [(k, v) for k, v in res.items() if k[0] == "right"]):
    if kl[1:3] != kr[1:3]: continue
    a = G.arm_points("left", vl[1], 0.1); b = G.arm_points("right", vr[1], 0.1)
    d = G.closest(a, b)
    gh = [min(np.sqrt(((p[:, None] - HEADW[None]) ** 2).sum(-1)).min() for p in pts.values()) for pts in (a, b)]
    a2 = G.arm_points("left", vl[0], 0.3); b2 = G.arm_points("right", vr[0], 0.3)
    d2 = G.closest(a2, b2)
    print(f"lean{kl[1]} tilt{kl[2]} sgnL{kl[3]:+d} sgnR{kr[3]:+d}: mate arm-arm {1000*d[0]:.0f} ({d[1]},{d[2]}) head {1000*gh[0]:.0f}/{1000*gh[1]:.0f}; grasp arm-arm {1000*d2[0]:.0f} ({d2[1]},{d2[2]})")
