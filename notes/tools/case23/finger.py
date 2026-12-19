"""Slices of a fingertip's collision shape: at each distance from the fingertip's end, its extent along the closing axis
(inner pad face and outer face) and along its width. Gripper frame: z along the finger, x the closing axis."""
import sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import armgeo as G
from yam_arena.constants import TCP_OFFSET, PAD_TIP_PAST_TCP, FINGER_OPEN
for nm, (xyz, Rm, ax) in (("tip_left", G.J7), ("tip_right", G.J8)):
    p = (G._link(nm) + ax * (FINGER_OPEN * 1.0)) @ Rm.T + xyz      # in the gripper frame, fully open
    q = p - np.array(TCP_OFFSET)                                  # relative to the tool point
    end = q[:, 2].max()
    print(nm, "points", len(p), "closing axis", np.round(Rm @ ax, 2), "end past tool", round(1000 * end, 1), "x range", np.round(1000 * q[:, 0].min(), 1), np.round(1000 * q[:, 0].max(), 1))
    for d0 in (0, 12, 14, 16, 18, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60, 66):
        m = (q[:, 2] <= end - d0 / 1000 + 1e-9) & (q[:, 2] >= end - (d0 + 2) / 1000)
        if m.sum() < 3:
            print(f"  {d0:2d}-{d0+2:2d} mm from the end: no vertices"); continue
        s = q[m]
        print(f"  {d0:2d}-{d0+2:2d} mm from the end: closing-axis x {1000*s[:,0].min():6.1f} .. {1000*s[:,0].max():6.1f}   width y {1000*s[:,1].min():6.1f} .. {1000*s[:,1].max():6.1f}   n {m.sum()}")
