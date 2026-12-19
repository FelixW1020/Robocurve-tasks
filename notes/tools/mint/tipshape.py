"""Fingertip collision shape in the tool frame (z along the fingers, x the closing axis, y across), by distance from its end."""
import sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import armgeo as A
from yam_arena import ik, station
from yam_arena.constants import READY, FINGER_OPEN
q = np.array(READY, float); base = station.BASES["right"]
p, Rm = ik.tcp_pose(q, base)
import fastik as F
frames = F.fk(q, F.BASES["right"], links=True)[4]
Tg = frames["joint6"]
for nm, (xyz, Rj, ax) in (("tip_left", A.J7), ("tip_right", A.J8)):
    pts = (A._link(nm) + ax * 0.0) @ Rj.T + xyz
    w = pts @ Tg[:3, :3].T + Tg[:3, 3]
    loc = (w - p) @ Rm
    print(nm, "n", len(loc), "x", loc[:, 0].min().round(4), loc[:, 0].max().round(4), "y", loc[:, 1].min().round(4), loc[:, 1].max().round(4), "z", loc[:, 2].min().round(4), loc[:, 2].max().round(4))
    zs = np.unique(loc[:, 2].round(3))
    for z in zs[::-1][:14]:
        s = loc[np.abs(loc[:, 2] - z) < 0.0006]
        print(f"   z {z*1000:6.1f}: x {s[:,0].min()*1000:6.1f}..{s[:,0].max()*1000:6.1f}  y {s[:,1].min()*1000:6.1f}..{s[:,1].max()*1000:6.1f}  n {len(s)}")
