import sys, numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import armgeo as A, fastik as F
from yam_arena.constants import TCP_OFFSET, FINGER_OPEN
np.set_printoptions(precision=1, suppress=True)
# gripper frame == tool frame shifted by TCP_OFFSET along z
for grip in (1.0, 0.1, 0.0):
    for nm, (xyz, Rm, ax) in (("tip_left", A.J7), ("tip_right", A.J8)):
        p = (A.PTS[nm] + ax * (FINGER_OPEN * grip)) @ Rm.T + xyz - np.array(TCP_OFFSET)
        print(grip, nm, "min", 1000*p.min(0), "max", 1000*p.max(0))
g = A.PTS["gripper"] - np.array(TCP_OFFSET)
print("gripper body min", 1000*g.min(0), "max", 1000*g.max(0))
# slices of gripper body along z (approach) : extents in x (closing) and y
for z0 in np.arange(-0.14, 0.0, 0.01):
    m = (g[:,2] >= z0) & (g[:,2] < z0+0.01)
    if m.any(): print("z %.0f..%.0f mm: x %.0f..%.0f  y %.0f..%.0f" % (1000*z0, 1000*z0+10, 1000*g[m,0].min(), 1000*g[m,0].max(), 1000*g[m,1].min(), 1000*g[m,1].max()))
t = (A.PTS["tip_left"] + A.J7[2]*(FINGER_OPEN*0.0)) @ A.J7[1].T + A.J7[0] - np.array(TCP_OFFSET)
for z0 in np.arange(-0.08, 0.02, 0.005):
    m = (t[:,2] >= z0) & (t[:,2] < z0+0.005)
    if m.any(): print("tipL z %.0f: x %.1f..%.1f  y %.1f..%.1f" % (1000*z0, 1000*t[m,0].min(), 1000*t[m,0].max(), 1000*t[m,1].min(), 1000*t[m,1].max()))
