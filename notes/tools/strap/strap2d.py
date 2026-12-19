"""Planar quasi-static model of the cable tie: a chain of rigid links on sprung hinges, clamped at the head, pressed on
by round obstacles (the tube, the pusher). Units: mm, N, N mm. Coordinates (y, z) from the tube's axis."""
import math
import numpy as np

SEG = 193.5 / 19
N = 19
EI = 1.4e9 * 3.6e-3 * (1.2e-3) ** 3 / 12 * 1e6        # N mm^2 (from N m^2)
KH = EI / SEG                                          # N mm / rad per hinge
HEAD = (6.5, 4.4)                                      # along the strap, through the slot
STRAP_Z = -HEAD[1] / 2 + 0.6
R_TUBE = 14.0
T = 1.2
KP = 20.0                                              # N/mm penalty


def chain(head, beta):
    """Joint positions P[0..N] (P[0] the strap's root) and link direction angles."""
    y, z, th = head
    t = np.array([math.cos(th), math.sin(th)]); n = np.array([-math.sin(th), math.cos(th)])
    root = np.array([y, z]) + HEAD[0] / 2 * t + STRAP_Z * n
    alpha = th - np.cumsum(beta)
    d = np.stack([np.cos(alpha), np.sin(alpha)], 1)
    P = np.vstack([root, root + np.cumsum(SEG * d, 0)])
    return P, alpha


def samples(P):
    """Contact points: each link's ends and middle, with the index of the link they are on."""
    pts, idx = [], []
    for i in range(N):
        for s in (0.25, 0.5, 0.75, 1.0):
            pts.append(P[i] + s * (P[i + 1] - P[i])); idx.append(i)
    return np.array(pts), np.array(idx)


def energy_grad(head, beta, obstacles, floor=None):
    """obstacles: list of (cy, cz, radius) keeping the strap's middle line outside radius + T/2."""
    P, alpha = chain(head, beta)
    pts, idx = samples(P)
    E = 0.5 * KH * float(beta @ beta)
    gp = np.zeros_like(pts)
    forces = []
    for (cy, cz, r) in obstacles:
        v = pts - np.array([cy, cz])
        dist = np.linalg.norm(v, axis=1)
        pen = np.maximum(0.0, r + T / 2 - dist)
        E += 0.5 * KP * float(pen @ pen)
        f = (KP * pen / np.maximum(dist, 1e-9))[:, None] * v          # force on the strap, pushing it out
        gp -= f
        forces.append(f.sum(0))
    if floor is not None:
        pen = np.maximum(0.0, floor + T / 2 - pts[:, 1])
        E += 0.5 * KP * float(pen @ pen)
        gp[:, 1] -= KP * pen
    g = KH * beta.copy()
    # d p / d beta_j = -perp(p - P[j]) for points on links i >= j (hinge j sits at P[j], the start of link j)
    for j in range(N):
        m = idx >= j
        if not m.any():
            continue
        rel = pts[m] - P[j]
        perp = np.stack([-rel[:, 1], rel[:, 0]], 1)
        g[j] += float((gp[m] * (-perp)).sum())
    return E, g, forces


def relax(head, beta, obstacles, floor=None, iters=200, tol=1e-6):
    beta = beta.copy()
    lam = 1e-3
    E, g, _ = energy_grad(head, beta, obstacles, floor)
    for _ in range(iters):
        if np.linalg.norm(g) < tol:
            break
        H = np.zeros((N, N)); h = 1e-5
        for j in range(N):
            b2 = beta.copy(); b2[j] += h
            H[:, j] = (energy_grad(head, b2, obstacles, floor)[1] - g) / h
        H = (H + H.T) / 2
        for _try in range(30):
            try:
                step = -np.linalg.solve(H + lam * KH * np.eye(N), g)
            except np.linalg.LinAlgError:
                lam *= 10; continue
            # no point of the strap may move more than 1 mm in one step: it must not jump through an obstacle
            moved = np.abs(chain(head, beta + step)[0] - chain(head, beta)[0]).max()
            if moved > 1.0:
                step *= 1.0 / moved
            E2, g2, _ = energy_grad(head, beta + step, obstacles, floor)
            if E2 < E - 1e-12:
                beta, E, g = beta + step, E2, g2
                lam = max(lam / 3, 1e-6)
                break
            lam *= 4
        else:
            break
    return beta


def tip_in_head(head, beta):
    """The tip in the head's frame (along the strap, through the slot), and the tail's direction there."""
    P, alpha = chain(head, beta)
    y, z, th = head
    t = np.array([math.cos(th), math.sin(th)]); n = np.array([-math.sin(th), math.cos(th)])
    rel = P[-1] - np.array([y, z])
    d = np.array([math.cos(alpha[-1]), math.sin(alpha[-1])])
    return np.array([rel @ t, rel @ n]), np.array([d @ t, d @ n])


def report(head, beta, obstacles, floor=None):
    E, g, forces = energy_grad(head, beta, obstacles, floor)
    tip, d = tip_in_head(head, beta)
    return dict(M0=KH * beta[0], tip=tip, dir=d, forces=forces, E=E, bends=np.degrees(beta))
