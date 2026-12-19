"""Offline gate 1: geometry of the lift, the plate's sweep, and reach of both hands (fast IK, real arm shapes)."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as A
from yam_arena import ik
from yam_arena.constants import READY

def frame(approach, closing):
    z = np.asarray(approach, float) / np.linalg.norm(approach)
    x = np.asarray(closing, float); x = x - z * (x @ z); x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])

ZK = 0.55; L = 0.395; ANK = 0.340; HB = 0.044; FOOT = 0.222; FW = 0.084; GAPK = 0.20
PW, PD, ZP = 0.178, 0.152, 0.160
def leg_pts(th, xk, yk):
    """points of shank (cylinder r 0.035..0.05) and foot box at knee angle th forward (toward -x)"""
    c, s = math.cos(th), math.sin(th)
    pts = []
    for r in np.linspace(0.05, ANK, 12):
        rad = np.interp(r, [0.05, 0.12, 0.25, ANK], [0.050, 0.054, 0.040, 0.031])
        for a in np.linspace(0, 2 * math.pi, 12, endpoint=False):
            pts.append((rad * math.cos(a), rad * math.sin(a), -r))
    for fx in np.linspace(-HB, FOOT - HB, 10):
        for fy in (-FW / 2, 0, FW / 2):
            for fz in (-L, -L + 0.03, -L + 0.06):
                pts.append((-fx, fy, fz))   # toes toward -x
    P = np.array(pts)
    # rotate about y so the foot swings toward -x: x' = x c - z s ... forward swing by th moves -z toward -x
    X = P[:, 0] * c + P[:, 2] * s
    Z = -P[:, 0] * s + P[:, 2] * c
    return np.column_stack([X + xk, P[:, 1] + yk, Z + ZK])

def sweep_clear(th, xk, yk, yh, x0, x1):
    P = leg_pts(th, xk, yk)
    m = (P[:, 0] > x0 - 0.005) & (P[:, 0] < x1 + 0.005)
    if not m.any():
        return 9.0
    d = np.hypot(P[m, 1] - yh, P[m, 2] - ZP)
    return float(d.min() - PW)

if __name__ == "__main__":
    xk = float(sys.argv[1]) if len(sys.argv) > 1 else 0.55
    yk, yh = 0.10, 0.215
    x0, x1 = xk - 0.207, xk - 0.055
    print("READY tcp", {a: np.round(F.fk(np.array(READY), F.BASES[a])[0] - [0, 0, F.TOP], 3) for a in ("left", "right")})
    for deg in (0, 20, 30, 35, 40, 45, 50, 55):
        th = math.radians(deg)
        print(f"lift {deg:2d} deg: plate-sweep clearance {1000 * sweep_clear(th, xk, yk, yh, x0, x1):7.1f} mm; heel-back low z {ZK - (L * math.cos(th) + HB * math.sin(th)):.3f}"
              f" ankle ({xk - ANK * math.sin(th):.3f}, {ZK - ANK * math.cos(th):.3f}) toe ({xk - L * math.sin(th) - (FOOT - HB) * math.cos(th):.3f}, {ZK - L * math.cos(th) + (FOOT - HB) * math.sin(th):.3f})")
    # rest angle on the plate
    for deg in np.arange(0, 30, 0.5):
        th = math.radians(deg)
        if ZK - (L * math.cos(th) + HB * math.sin(th)) >= ZP and deg > 7:
            print("rest angle on plate", deg, "heel x", round(xk - L * math.sin(th) + HB * math.cos(th), 3), "plate x", round(x0, 3), round(x1, 3)); break
    # reach: hold hand on the shank (pads medial/lateral), from the front leaning alpha, at RG below the knee
    for arm, sgn in (("right", 1.0), ("left", 1.0), ("left", -1.0), ("right", -1.0)):
        for RG in (0.22, 0.27):
            for alpha in (30, 45, 60):
                ap = np.array([math.sin(math.radians(alpha)), 0, -math.cos(math.radians(alpha))])
                R = frame(ap, (0, 1, 0))
                row = []
                q = np.array(READY, float)
                for deg in (0, 15, 30, 45, 50):
                    th = math.radians(deg)
                    p = np.array([xk - RG * math.sin(th), sgn * yk, ZK - RG * math.cos(th)])
                    best = None
                    for seed in (q, np.array(READY, float)):
                        qq, pe, re = F.solve(arm, p, R, seed, iters=300)
                        if best is None or pe + re < best[1] + best[2]:
                            best = (qq, pe, re)
                    q = best[0]
                    room = float(np.minimum(q - ik.LOWER, ik.UPPER - q).min())
                    row.append(f"{deg}:{best[1]:.0f}mm/{best[2]:.0f}d/r{room:.2f}")
                print(f"hold {arm:5s} leg y{sgn * yk:+.2f} RG {RG} alpha {alpha}: " + "  ".join(row))
