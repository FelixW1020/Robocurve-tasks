import sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import armgeo as A
from yam_arena.constants import TCP_OFFSET, FINGER_OPEN
tcp = np.array(TCP_OFFSET)
for nm, (xyz, Rm, ax) in (("tip_left", A.J7), ("tip_right", A.J8)):
    for grip in (1.0, 0.17):
        p = (A.PTS[nm] + ax * (FINGER_OPEN * grip)) @ Rm.T + xyz - tcp   # gripper frame, origin at the tool point
        print(nm, "grip", grip, "extent x", p[:, 0].min().round(4), p[:, 0].max().round(4), "y", p[:, 1].min().round(4), p[:, 1].max().round(4), "z", p[:, 2].min().round(4), p[:, 2].max().round(4))
        for z0, z1 in ((0.005, 0.013), (-0.003, 0.005), (-0.012, -0.003), (-0.03, -0.012), (-0.06, -0.03)):
            s = p[(p[:, 2] >= z0) & (p[:, 2] < z1)]
            if len(s):
                print(f"   z {z0:+.3f}..{z1:+.3f}: x {s[:,0].min():+.4f}..{s[:,0].max():+.4f}  y {s[:,1].min():+.4f}..{s[:,1].max():+.4f}")
g = A.PTS["gripper"] - tcp
print("housing x", g[:, 0].min().round(3), g[:, 0].max().round(3), "y", g[:, 1].min().round(3), g[:, 1].max().round(3), "z", g[:, 2].min().round(3), g[:, 2].max().round(3))
