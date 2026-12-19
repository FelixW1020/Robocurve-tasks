import math, sys
import numpy as np
sys.path.insert(0, ".")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import armgeo as A
F = A.F
from yam_arena import task_file
T = task_file.load("task.py").module
K = T.K
top = np.array([0, 0, T.TOP])
for lean in (30, 45, 60):
    a = math.radians(lean)
    R0 = F.frame((math.sin(a), 0, -math.cos(a)), (0, -1, 0))
    for label, origin in (("pick", T.clog_start()), ("carry", np.array([0.334, 0.0, T.TOP + K.SOLE_T + 0.005]))):
        p = origin + (0.030, 0, 0.012)
        r = F.reach("right", p - top, R0)
        pts = A.arm_points("right", r[3], 0.7, skip=())
        low = {k: round((v[:, 2].min() - T.TOP) * 1000) for k, v in pts.items()}
        print(f"lean {lean} {label}: tool z {round((p[2]-T.TOP)*1000)} mm, IK ok {F.ok(r, room=0.03)} room {r[2]:.2f}, lowest point of each link above the table (mm): {low}")
