"""Dense points on the two fingers and the gripper body (sampled inside each convex collision piece from the URDF), for
clearance checks where mesh corners alone miss an edge crossing a thin wall."""
import re, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as A
from yam_arena.constants import FINGER_OPEN
from yam_arena.urdf import rpy_matrix

_rng = np.random.default_rng(1)

def _pieces(name):
    m = re.search(r'<link name="%s">(.*?)</link>' % name, A.TXT, re.S)
    out = []
    for c in re.findall(r"<collision.*?</collision>", m.group(1), re.S):
        o = re.search(r'origin xyz="([^"]+)" rpy="([^"]+)"', c)
        f = re.search(r'filename="([^"]+)"', c).group(1)
        xyz = np.array([float(v) for v in o.group(1).split()])
        Rm = rpy_matrix(np.array([float(v) for v in o.group(2).split()]))
        out.append(A._stl(A.ROOT + "/" + f) @ Rm.T + xyz)
    return out

def _fill(verts, n=120):
    """Points inside the convex hull of verts: random convex mixes of four corners, plus the corners."""
    idx = _rng.integers(0, len(verts), size=(n, 4))
    w = _rng.dirichlet(np.ones(4) * 0.6, size=n)
    return np.vstack([verts, (verts[idx] * w[:, :, None]).sum(1)])

PIECES = {n: [_fill(p) for p in _pieces(n)] for n in ("tip_left", "tip_right", "gripper")}

def hand_points(arm, q, grip=1.0):
    """{part: world points} for the fingers and the gripper body; grip 0..1 as in armgeo.arm_points."""
    frames = F.fk(np.asarray(q, float), F.BASES[arm], links=True)[4]
    Tg = frames["joint6"]
    out = {"gripper": np.vstack(PIECES["gripper"]) @ Tg[:3, :3].T + Tg[:3, 3]}
    for nm, (xyz, Rm, ax) in (("tip_left", A.J7), ("tip_right", A.J8)):
        p = (np.vstack(PIECES[nm]) + ax * (FINGER_OPEN * grip)) @ Rm.T + xyz
        out[nm] = p @ Tg[:3, :3].T + Tg[:3, 3]
    return out

if __name__ == "__main__":
    print({n: [len(p) for p in v] for n, v in PIECES.items()})
