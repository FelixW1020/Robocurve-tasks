"""Which shapes overlap for a given knee angle, clog place and right-hand tool point? (hull-vs-hull by sampling)"""
import math, sys
import numpy as np
sys.path.insert(0, ".")
from yam_arena import task_file
import demo as D

T = task_file.load("task.py").module
K = T.K

def planes(pts):
    out = []
    for f in K.hull_faces(pts):
        a, b, c = pts[f[0]], pts[f[1]], pts[f[2]]
        n = np.cross(b - a, c - a); n /= np.linalg.norm(n)
        out.append((n, n @ a))
    return out

def dense(pts):
    """Points over a hull's surface: its vertices, edge midpoints and face centres."""
    fs = K.hull_faces(pts)
    out = [pts]
    for f in fs:
        v = pts[f]
        out.append(v.mean(0)[None])
        out.append((v + np.roll(v, -1, 0)) / 2)
        out.append((v + v.mean(0)) / 2)
    return np.vstack(out)

def depth(points, pl):
    """How deep each point is inside the hull given by planes (positive = inside)."""
    d = np.full(len(points), np.inf)
    for n, c in pl:
        d = np.minimum(d, c - points @ n)
    return d

def box_pts(lo, hi):
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])

def hand_parts(tool, rot, gap_):
    parts = {"housing": box_pts((-0.051, -0.033, -0.144), (0.051, 0.033, -0.071))}
    for s, nm in ((-1.0, "finger-"), (1.0, "finger+")):
        x0, x1 = sorted((s * gap_ / 2, s * (gap_ / 2 + 0.006)))
        parts[nm + "tip"] = box_pts((x0, -0.014, -0.02), (x1, 0.014, 0.013))
        x0, x1 = sorted((s * gap_ / 2, s * (gap_ / 2 + 0.012)))
        parts[nm + "mid"] = box_pts((x0, -0.022, -0.045), (x1, 0.022, -0.02))
        x0, x1 = sorted((s * gap_ / 2, s * (gap_ / 2 + 0.024)))
        parts[nm + "root"] = box_pts((x0, -0.034, -0.071), (x1, 0.034, -0.045))
    return {k: v @ rot.T + tool for k, v in parts.items()}

def probe(deg, clog, tool=None, gap_=0.072, strap=K.STRAP_REST, quiet=False):
    knee = T.knee_world()
    R = D.rot_y(-math.radians(deg))
    groups = {"leg": [p @ R.T + knee for p, _ in K.leg_pieces()],
              "clog": [p + clog for p, _ in K.clog_pieces()],
              "strap": [p @ D.rot_y(strap).T + clog + (K.PIVOT[0], 0, K.PIVOT[1]) for p, _ in K.strap_pieces()]}
    if tool is not None:
        groups["hand"] = list(hand_parts(np.asarray(tool, float), D.R_GRIP, gap_).values())
    hits = []
    for a, b in (("leg", "clog"), ("leg", "strap"), ("leg", "hand")):
        if b not in groups:
            continue
        for i, pa in enumerate(groups[a]):
            da = dense(pa); pla = planes(pa)
            for j, pb in enumerate(groups[b]):
                if (pa.min(0) > pb.max(0)).any() or (pb.min(0) > pa.max(0)).any():
                    continue
                d = max(depth(da, planes(pb)).max(), depth(dense(pb), pla).max())
                if d > 0.0003:
                    hits.append((round(d * 1000, 1), f"{a}[{i}] in {b}[{j}]", np.round(pb.mean(0) - clog, 3).tolist()))
    hits.sort(reverse=True)
    if not quiet:
        print(f"knee {deg} clog {np.round(clog - [0, 0, T.TOP], 4)}: {len(hits)} overlaps", hits[:6])
    return hits

if __name__ == "__main__":
    top = np.array([0, 0, T.TOP])
    # run r3, step 230 and 240
    probe(28.0, np.array([0.3149, -0.0012, 0.0181]) + top, np.array([0.3775, -0.0013, 0.0305]) + top)
    probe(30.1, np.array([0.3255, -0.0031, 0.0159]) + top, np.array([0.3880, -0.0016, 0.0283]) + top)
    probe(28.0, np.array([0.3340, 0.0, 0.0200]) + top, np.array([0.3960, 0.0, 0.0320]) + top)
