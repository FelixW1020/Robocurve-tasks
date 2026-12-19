"""Finger outline in the tool frame, and the left hand's reach above the held leg (for clearances the plan depends on)."""
import sys, math
import numpy as np
from g4 import F, A, D, UP, sols
X, Y, Z = np.eye(3)
q = np.array([0, 1.0, 1.0, -0.6, 0, 0]); fr = F.fk(q, F.BASES["right"], links=True)
p_tcp, R = fr[0], fr[1]
pts = D.hand_points("right", q, 0.0)
print("tool frame: x closing, y across the fingers, z along them (0 at the tool point); fingers closed")
for name in ("tip_left", "tip_right", "gripper"):
    loc = (pts[name] - p_tcp) @ R
    print(f" {name}: x {1000*loc[:,0].min():.0f}..{1000*loc[:,0].max():.0f}  y {1000*loc[:,1].min():.0f}..{1000*loc[:,1].max():.0f}  z {1000*loc[:,2].min():.0f}..{1000*loc[:,2].max():.0f} mm")
loc = np.vstack([(pts[n] - p_tcp) @ R for n in ("tip_left", "tip_right")])
for z0 in range(10, -80, -10):
    sel = (loc[:, 2] * 1000 <= z0 + 3) & (loc[:, 2] * 1000 > z0 - 10)
    if sel.any():
        print(f"   fingers {z0 - 10:4d}..{z0 + 3:3d} mm along: half-width across {1000*np.abs(loc[sel,1]).max():5.1f}, outer faces at x {1000*loc[sel,0].min():6.1f} .. {1000*loc[sel,0].max():5.1f}")
g = (pts["gripper"] - p_tcp) @ R
for z0 in range(-50, -150, -20):
    sel = (g[:, 2] * 1000 <= z0) & (g[:, 2] * 1000 > z0 - 20)
    if sel.any():
        print(f"   body {z0 - 20:4d}..{z0:4d} mm along: x {1000*g[sel,0].min():6.1f}..{1000*g[sel,0].max():5.1f}, y {1000*g[sel,1].min():6.1f}..{1000*g[sel,1].max():5.1f}")
