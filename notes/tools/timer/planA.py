"""Offline gate for the twist-timer task, plan A: the timer stays on the counter; one hand, leaning forward, holds
the lower part; the other, top-down, turns the upper part about the vertical. Real collision meshes (clog/armgeo)."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as G
from yam_arena.constants import READY

R_T, H_T, SPLIT = 0.030, 0.060, 0.028
TOP = F.TOP


def frame(approach, closing):
    z = np.asarray(approach, float) / np.linalg.norm(approach)
    x = np.asarray(closing, float); x = x - z * (x @ z); x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])


def seeds():
    out = [np.array(READY, float)]
    for q6 in (-2.0, -1.0, 1.0, 2.0):
        s = np.array(READY, float); s[5] = q6; out.append(s)
    for q1 in (-0.6, 0.6):
        s = np.array(READY, float); s[0] = q1; out.append(s)
    return out


def best(arm, p, R, extra=()):
    out = None
    for s in list(extra) + seeds():
        q, pe, re = F.solve(arm, p, R, s, iters=250)
        if out is None or pe + 0.3 * re < out[1] + 0.3 * out[2]:
            out = (q, pe, re)
    return out


def table_clear(pts):
    return min(float(p[:, 2].min()) for p in pts.values()) - TOP


def part_clear(pts, c, z0, z1, names=None):
    """Least radial clearance (m) of the given links' points from a cylinder of the timer between heights z0 and z1."""
    best_d = 9.0
    for n, p in pts.items():
        if names and n not in names:
            continue
        z = p[:, 2] - TOP
        m = (z > z0) & (z < z1)
        if m.any():
            r = np.hypot(p[m, 0] - c[0], p[m, 1] - c[1])
            best_d = min(best_d, float(r.min()) - R_T)
    return best_d


def hold(arm, c, lean, psi, zt=0.014):
    a = (math.sin(lean) * math.cos(psi), math.sin(lean) * math.sin(psi), -math.cos(lean))
    cl = (math.sin(psi), -math.cos(psi), 0.0)       # both arms solve with the closing axis this way round
    return best(arm, (c[0], c[1], zt), frame(a, cl))


def twist(arm, c, yaw, zt=0.047, seed=None):
    cl = (math.cos(yaw), math.sin(yaw), 0.0)
    return best(arm, (c[0], c[1], zt), frame((0, 0, -1), cl), extra=[seed] if seed is not None else [])


if __name__ == "__main__":
    grip = 0.060 / 0.0939
    for holder, twister in (("left", "right"), ("right", "left")):
        for c in ((0.25, 0.0), (0.30, 0.0), (0.25, -0.10), (0.25, 0.10), (0.20, 0.0)):
            for lean_deg in (65,):
                for psi_deg in (0, 25, -25):
                    qh, pe, re = hold(holder, c, math.radians(lean_deg), math.radians(psi_deg))
                    if pe > 1.0 or re > 0.5:
                        continue
                    ph = G.arm_points(holder, qh, grip)
                    tc = table_clear(ph)
                    up = part_clear(ph, c, SPLIT + 0.001, H_T + 0.05)
                    if tc < 0.0005:
                        continue
                    row, seed = [], None
                    for yaw in range(-180, 180, 15):
                        qt, pe2, re2 = twist(twister, c, math.radians(yaw), seed=seed)
                        if pe2 > 1.0 or re2 > 0.5:
                            row.append("."); seed = None; continue
                        seed = qt
                        pt = G.arm_points(twister, qt, grip)
                        d = G.closest(ph, pt)[0]
                        lo = part_clear(pt, c, 0.0, SPLIT - 0.001)
                        row.append("o" if d > 0.006 and lo > 0.001 else ("c" if d <= 0.006 else "l"))
                    s = "".join(row)
                    run = max((len(r) for r in s.split(".") if set(r) <= {"o"} or True), default=0)
                    longest = max((len(r) for r in "".join(ch if ch == "o" else " " for ch in s).split()), default=0)
                    print(f"hold {holder:5s} c {c} lean {lean_deg} psi {psi_deg:+3d}: table {1000*tc:5.1f} mm, upper-part clearance {1000*up:5.1f} mm | twist {s} | longest ok run {15*longest} deg")
