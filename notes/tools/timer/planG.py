"""Offline gate for the twist-timer task, plan G: the timer is held in the air on its side between two hands that
face each other, one on each part, and both wrists roll in opposite senses (joint 6 only)."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as G
from yam_arena.constants import READY

H_T, SPLIT = 0.060, 0.028
T_IN, B_IN = 0.015, 0.012          # tool points this far in from the top face and from the bottom face
TOP = F.TOP


def frame(approach, closing):
    z = np.asarray(approach, float) / np.linalg.norm(approach)
    x = np.asarray(closing, float); x = x - z * (x @ z); x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])


def seeds(arm):
    out = [np.array(READY, float)]
    for q1 in (0.8, 1.3, -0.8, -1.3):
        for q5 in (-1.0, 0.0, 1.0):
            s = np.array(READY, float); s[0] = q1; s[4] = q5; out.append(s)
    return out


def side(arm, centre, alpha, roll, seed=None):
    """IK for a hand on the timer's own end: the right hand on the top part, the left on the bottom. The timer's
    axis is level; its top faces back along the right hand's approach ``(cos alpha, sin alpha, 0)``."""
    a = np.array([math.cos(alpha), math.sin(alpha), 0.0])
    c = np.asarray(centre, float)
    if arm == "right":
        p, ap = c - (H_T / 2 - T_IN) * a, a
    else:
        p, ap = c + (H_T / 2 - B_IN) * a, -a
    u = np.array([0.0, 0.0, 1.0]); v = np.cross(ap, u)
    cl = math.cos(roll) * u + math.sin(roll) * v
    R = frame(ap, cl)
    best = None
    for s in ([seed] if seed is not None else []) + seeds(arm):
        q, pe, re = F.solve(arm, p, R, s, iters=250)
        if best is None or pe + 0.3 * re < best[1] + 0.3 * best[2]:
            best = (q, pe, re)
        if seed is not None and pe < 0.5 and re < 0.3:
            break
    return best


def sweep(arm, centre, alpha):
    """Joint 6 (deg) at each roll that solves, following one branch."""
    out, seed = {}, None
    for roll in range(-180, 181, 15):
        q, pe, re = side(arm, centre, alpha, math.radians(roll), seed)
        if pe < 0.8 and re < 0.4:
            out[roll] = q; seed = q
        else:
            seed = None
    return out


if __name__ == "__main__":
    grip = 0.060 / 0.0939
    for z in (0.11, 0.14):
        for x in (0.22, 0.28, 0.34):
            for y in (0.0,):
                for alpha_deg in (90, 70, 110):
                    c = (x, y, z)
                    al = math.radians(alpha_deg)
                    r, l = sweep("right", c, al), sweep("left", c, al)
                    def runs(d):
                        ks = sorted(d); best, cur = [], []
                        for k in ks:
                            if cur and k - cur[-1] == 15: cur.append(k)
                            else: cur = [k]
                            if len(cur) > len(best): best = list(cur)
                        return best
                    rr, lr = runs(r), runs(l)
                    msg = f"c {c} alpha {alpha_deg}: right rolls {rr[0] if rr else None}..{rr[-1] if rr else None}, left rolls {lr[0] if lr else None}..{lr[-1] if lr else None}"
                    if rr and lr:
                        worst = 9.0
                        for i in range(0, min(len(rr), len(lr)), 2):
                            pr = G.arm_points("right", r[rr[i]], grip); pl = G.arm_points("left", l[lr[-1 - i]], grip)
                            d = G.closest(pr, pl)
                            tab = min(min(float(p[:, 2].min()) for p in pr.values()), min(float(p[:, 2].min()) for p in pl.values())) - TOP
                            if d[0] < worst: worst = d[0]; who = d[1:]
                        msg += f" | arms closest {1000*worst:.0f} mm {who}, table {1000*tab:.0f} mm"
                    print(msg, flush=True)
