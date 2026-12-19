"""Clearance between the two arms at the catch, for several ways of holding the ball above the drop spot (right hand)
and of waiting round the fall line (left hand)."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as A
R_BALL, H = 0.033, 0.35

def lean_frame(phi, lean):
    h = np.array([math.cos(phi), math.sin(phi), 0.0]); side = np.array([-math.sin(phi), math.cos(phi), 0.0])
    a = math.radians(lean)
    return F.frame(-np.array([0, 0, 1.0]) * math.cos(a) + h * math.sin(a), side)

def sol(arm, p, R):
    best = None
    for Rr in (R, R @ np.diag([-1.0, -1.0, 1.0])):
        pe, re, room, q = F.reach(arm, p, Rr)
        if pe < 1.0 and re < 1.0 and room > 0.05 and (best is None or room > best[0]):
            best = (room, q)
    return best

def ball_clear(pts_by_link, D, z_lo, z_hi):
    """Smallest horizontal distance from the fall line to any arm point between two heights, less the ball's radius."""
    best = 9.0
    for n, p in pts_by_link.items():
        m = (p[:, 2] > z_lo + F.TOP) & (p[:, 2] < z_hi + F.TOP)
        if m.any():
            best = min(best, float(np.hypot(p[m, 0] - D[0], p[m, 1] - D[1]).min()) - R_BALL)
    return best

for D in ((0.30, -0.17), (0.26, -0.16), (0.30, -0.12), (0.24, -0.20)):
    zr, zc = H + R_BALL, 0.555 * H + R_BALL
    print("D", D)
    for rl, rphi in ((66, 0), (55, 0), (66, 30), (55, 30), (66, -30), (45, 30)):
        r = sol("right", (D[0], D[1], zr), lean_frame(math.radians(rphi), rl))
        if r is None:
            print(f"  R lean {rl} heading {rphi}: no"); continue
        pr = A.arm_points("right", r[1], 0.92)
        row = []
        for lphi in (0, -30, 30, -90, -60):
            l = sol("left", (D[0], D[1], zc), lean_frame(math.radians(lphi), 90.0))
            if l is None:
                row.append(f"L{lphi:+d}: no"); continue
            pl = A.arm_points("left", l[1], 0.92)
            d = A.closest(pr, pl)
            # is the fall line clear of both arms below the ball's start (except between the fingers)?
            cr = ball_clear({k: v for k, v in pr.items()}, D, 0.0, zr - 0.02)
            cl = ball_clear({k: v for k, v in pl.items() if not k.startswith("tip")}, D, 0.0, 0.5)
            row.append(f"L{lphi:+d}: apart {1000*d[0]:.0f} ({d[1]},{d[2]}) Rline {1000*cr:.0f} Lline {1000*cl:.0f} room {math.degrees(l[0]):.0f}")
        print(f"  R lean {rl} heading {rphi:+d} room {math.degrees(r[0]):.0f}: " + " | ".join(row), flush=True)
