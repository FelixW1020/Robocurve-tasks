import sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as A
from yam_arena.constants import READY, PAD_TIP_PAST_TCP
q = np.array(READY, float)
p, R = F.fk(q, F.BASES["right"])[:2]
for g in (0.016,):
    pts = A.arm_points("right", q, g / 0.0939)
    for tip in ("tip_left", "tip_right", "gripper"):
        loc = (pts[tip] - p) @ R            # tool frame: x closing, y width, z approach
        print(tip, "points", len(loc), "x", np.round(loc[:,0].min()*1000,1), np.round(loc[:,0].max()*1000,1), "y", np.round(loc[:,1].min()*1000,1), np.round(loc[:,1].max()*1000,1), "z", np.round(loc[:,2].min()*1000,1), np.round(loc[:,2].max()*1000,1))
        for z0 in range(10, -100, -10):
            m = (loc[:, 2] <= z0 / 1000) & (loc[:, 2] > (z0 - 10) / 1000)
            if m.sum():
                print(f"   z {z0-10:4d}..{z0:4d} mm past the tool point: x {loc[m,0].min()*1000:6.1f}..{loc[m,0].max()*1000:6.1f}  y {loc[m,1].min()*1000:6.1f}..{loc[m,1].max()*1000:6.1f}  ({m.sum()} pts)")
