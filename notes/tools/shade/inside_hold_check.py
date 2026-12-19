import math, os, sys
import numpy as np
TASK = "/Users/felixwang1020/wt-shade/tasks/fit-a-lampshade-on-a-table-lamp"
sys.path.insert(0, TASK)
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import armgeo as A
from yam_arena import ik, station, task_file
T = task_file.load(TASK + "/task.py").module
K = T.K
import demo as D
sp, sq = T.shade_start()
BOX = K.shade_boxes()
for k in (0, 1, 5):
    top, t, d, n = K.panel_frame(k)
    print("panel", k, "top mid", np.round(top * 1000, 1), "t", np.round(t, 2), "n", np.round(n, 2))
for along in (0.0, -0.006):
    D.LEAN, D.DEPTH, D.ALONG = 58.0, 0.007, along
    p = D.plan(T)
    right = D.Hand("right", station.BASES["right"])
    right.q = D.best_ik(right, p["take"] + 0.07 * D.UP, p["hold_rot"])
    right._solve(p["take"], p["hold_rot"])
    print("along", along, "tool in shade frame mm", np.round((right.pos - sp) * 1000, 1), "closing", np.round(right.rot[:, 0], 2), "approach", np.round(right.rot[:, 2], 2))
    for g in (0.016, 0.003):
        pts = A.arm_points("right", right.q, g / 0.0939)
        for tip in ("tip_left", "tip_right"):
            q = (pts[tip] - sp) @ K._rotation(sq)
            print(f"  gap {g*1000:.0f} {tip}: centre {np.round(q.mean(0)*1000,1)} span x {q[:,0].min()*1000:.1f}..{q[:,0].max()*1000:.1f} y {q[:,1].min()*1000:.1f}..{q[:,1].max()*1000:.1f} z {q[:,2].min()*1000:.1f}..{q[:,2].max()*1000:.1f}")
            for k in (1, 5):
                best = (9, None)
                for i in range(k * K.STRIPS, (k + 1) * K.STRIPS):
                    c, rot, size = BOX[i]
                    e = np.abs((q - c) @ rot) - size / 2
                    dd = np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(axis=1), 0)
                    j = int(dd.argmin())
                    if dd[j] < best[0]:
                        best = (float(dd[j]), q[j])
                print(f"     nearest to panel {k}: {best[0]*1000:.1f} mm at {np.round(best[1]*1000,1)}")
