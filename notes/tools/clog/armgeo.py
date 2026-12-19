"""Both arms' real collision shapes (from the URDF's convex meshes) for given joint angles; closest approach between them."""
import math, re, struct, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from yam_arena import YAM_URDF
from yam_arena.constants import FINGER_OPEN
from yam_arena.urdf import rpy_matrix

ROOT = str(YAM_URDF).rsplit("/", 1)[0]
TXT = open(YAM_URDF).read()

def _stl(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return np.unique(a["v"].reshape(-1, 3).astype(float).round(4), axis=0)

def _link(name):
    m = re.search(r'<link name="%s">(.*?)</link>' % name, TXT, re.S)
    out = []
    for c in re.findall(r"<collision.*?</collision>", m.group(1), re.S):
        o = re.search(r'origin xyz="([^"]+)" rpy="([^"]+)"', c)
        f = re.search(r'filename="([^"]+)"', c).group(1)
        xyz = np.array([float(v) for v in o.group(1).split()])
        Rm = rpy_matrix(np.array([float(v) for v in o.group(2).split()]))
        out.append(_stl(ROOT + "/" + f) @ Rm.T + xyz)
    return np.vstack(out) if out else np.zeros((0, 3))

def _joint(name):
    m = re.search(r'<joint name="%s".*?</joint>' % name, TXT, re.S).group(0)
    o = re.search(r'origin xyz="([^"]+)" rpy="([^"]+)"', m)
    ax = np.array([float(v) for v in re.search(r'axis xyz="([^"]+)"', m).group(1).split()])
    return np.array([float(v) for v in o.group(1).split()]), rpy_matrix(np.array([float(v) for v in o.group(2).split()])), ax

LINKS = ["link1", "link2", "link3", "link4", "link5", "gripper"]
_rng = np.random.default_rng(0)
def _thin(p, n=500):
    return p if len(p) <= n else p[_rng.choice(len(p), n, replace=False)]
PTS = {n: _thin(_link(n)) for n in LINKS + ["tip_left", "tip_right"]}
J7, J8 = _joint("joint7"), _joint("joint8")

def arm_points(arm, q, grip=1.0, skip=("link1",)):
    """World points of the arm's collision shapes, by link."""
    frames = F.fk(np.asarray(q, float), F.BASES[arm], links=True)[4]
    frames = {n: frames[f"joint{i + 1}"] for i, n in enumerate(LINKS)}
    out = {}
    for n in LINKS:
        if n in skip:
            continue
        Tm = frames[n]
        out[n] = PTS[n] @ Tm[:3, :3].T + Tm[:3, 3]
    Tg = frames["gripper"]
    for nm, (xyz, Rm, ax) in (("tip_left", J7), ("tip_right", J8)):
        p = (PTS[nm] + ax * (FINGER_OPEN * grip)) @ Rm.T + xyz
        out[nm] = p @ Tg[:3, :3].T + Tg[:3, 3]
    return out

def closest(a, b):
    best = (9.0, None, None)
    for na, pa in a.items():
        for nb, pb in b.items():
            if (pa.min(0) - pb.max(0)).max() > best[0] or (pb.min(0) - pa.max(0)).max() > best[0]:
                continue
            d = np.sqrt(((pa[:, None] - pb[None]) ** 2).sum(-1)).min()
            if d < best[0]:
                best = (float(d), na, nb)
    return best

if __name__ == "__main__":
    q = np.array([0.3, 1.1, 0.9, -0.4, 0.5, 0.7])
    a = arm_points("right", q, 0.7)
    p, R = F.fk(q, F.BASES["right"])[:2]
    print("tool", np.round(p, 3), "gripper pts centre", np.round(a["gripper"].mean(0), 3), "tips", np.round(a["tip_left"].mean(0), 3), np.round(a["tip_right"].mean(0), 3))
