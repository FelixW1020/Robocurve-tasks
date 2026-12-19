"""Fast IK for one YAM arm (geometric Jacobian). Positions relative to the table top and the arm-base midpoint."""
import math
import numpy as np
from yam_arena import YAM_URDF, ik, station
from yam_arena.constants import ARM_JOINTS, TCP_OFFSET
from yam_arena.task_file import TABLE_TOP
from yam_arena.urdf import parse_joints, rpy_matrix

TOP = TABLE_TOP["station"]
BASES = {k: np.array(v, float) for k, v in station.BASES.items()}
_J = parse_joints(YAM_URDF)
LOWER, UPPER = ik.LOWER, ik.UPPER


def _chain():
    # joints from base to gripper in order
    by_child = {j.child: j for j in _J.values()}
    out, link = [], "gripper"
    while link != "base":
        j = by_child[link]
        out.append(j)
        link = j.parent
    return out[::-1]


CHAIN = _chain()
ORIG = []
for j in CHAIN:
    t = np.eye(4); t[:3, :3] = rpy_matrix(j.rpy); t[:3, 3] = j.xyz
    ORIG.append((t, j.axis / np.linalg.norm(j.axis), j.name, j.type))
QIDX = {n: i for i, n in enumerate(ARM_JOINTS)}
TCP = np.array(TCP_OFFSET)


def _rot(axis, a):
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * (k @ k)


def fk(q, base, links=False):
    T = np.eye(4); T[:3, 3] = base
    axes, origins, frames = [], [], {}
    for t, axis, name, typ in ORIG:
        T = T @ t
        if name in QIDX and typ != "fixed":
            axes.append(T[:3, :3] @ axis); origins.append(T[:3, 3].copy())
            R = np.eye(4); R[:3, :3] = _rot(axis, q[QIDX[name]])
            T = T @ R
        frames[name] = T.copy()
    p = T[:3, :3] @ TCP + T[:3, 3]
    if links:
        return p, T[:3, :3], axes, origins, frames
    return p, T[:3, :3], axes, origins


def _rotvec(Rt, R):
    M = Rt @ R.T
    c = max(-1.0, min(1.0, (np.trace(M) - 1) / 2)); a = math.acos(c)
    if a < 1e-9:
        return np.zeros(3)
    v = np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]])
    n = np.linalg.norm(v)
    if n < 1e-9:   # near 180 deg
        w, V = np.linalg.eigh((M + M.T) / 2); return V[:, -1] * a
    return v / n * a


def solve(arm, p, R, seed, iters=150, damping=0.05, w=0.3):
    base = BASES[arm]; q = np.array(seed, float); tgt = np.array([p[0], p[1], p[2] + TOP])
    for _ in range(iters):
        pp, RR, axes, origins = fk(q, base)
        e = np.r_[tgt - pp, w * _rotvec(R, RR)]
        if np.linalg.norm(e) < 1e-5:
            break
        Jm = np.zeros((6, 6))
        for i in range(6):
            Jm[:3, i] = np.cross(axes[i], pp - origins[i]); Jm[3:, i] = w * axes[i]
        q = np.clip(q + Jm.T @ np.linalg.solve(Jm @ Jm.T + damping ** 2 * np.eye(6), e), LOWER, UPPER)
    pp, RR, _, _ = fk(q, base)
    return q, 1000 * float(np.linalg.norm(tgt - pp)), math.degrees(float(np.linalg.norm(_rotvec(R, RR))))


SEEDS = [[0, 1, 1, -0.6, 0, 0], [0, 1, 1, -0.6, 0, 1.57], [0, 1, 1, -0.6, 0, -1.57], [0.6, 1.2, 1.0, 0, 0.8, 0],
         [-0.6, 1.2, 1.0, 0, -0.8, 0], [0, 0.6, 0.6, 0.6, 0, 0], [0.8, 1.5, 1.5, -0.3, 1.2, 1.0],
         [-0.8, 1.5, 1.5, -0.3, -1.2, -1.0], [0.5, 2.0, 2.0, 0.5, 1.0, -1.0], [-0.5, 2.0, 2.0, 0.5, -1.0, 1.0],
         [1.2, 1.0, 1.2, 0.3, 1.4, 0.5], [-1.2, 1.0, 1.2, 0.3, -1.4, -0.5]]


def reach(arm, p, R, seeds=None, all_=False):
    """Best (err_mm, rot_deg, room, q); or every distinct good solution with all_=True."""
    best, sols = None, []
    for s in (SEEDS if seeds is None else seeds):
        q, pe, re = solve(arm, p, R, s)
        room = float(np.minimum(q - LOWER, UPPER - q).min())
        good = pe < 1.0 and re < 1.0
        if good and not any(np.abs(q - o[3]).max() < 0.05 for o in sols):
            sols.append((pe, re, room, q))
        key = (not good, -room if good else pe + re)
        if best is None or key < best[0]:
            best = (key, pe, re, room, q)
    return sols if all_ else best[1:]


def ok(r, room=0.08):
    return r[0] < 1.0 and r[1] < 1.0 and r[2] >= room


def frame(approach, closing):
    z = np.asarray(approach, float) / np.linalg.norm(approach)
    x = np.asarray(closing, float); x = x - z * (x @ z); x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])


if __name__ == "__main__":
    # check against the stock solver's FK
    q = np.array([0.3, 1.1, 0.9, -0.4, 0.5, 0.7])
    p1, R1 = ik.tcp_pose(q, BASES["left"]); p2, R2, _, _ = fk(q, BASES["left"])
    print("fk match", np.abs(p1 - p2).max(), np.abs(R1 - R2).max())
