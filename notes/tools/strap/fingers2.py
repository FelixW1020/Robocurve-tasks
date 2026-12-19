import glob, os, sys, struct, math
import numpy as np
sys.path.insert(0, "/data/yam-isaac-lab-arena")
from yam_arena import YAM_URDF
from yam_arena.urdf import rpy_matrix
import xml.etree.ElementTree as ET
root = ET.parse(YAM_URDF).getroot()
base = os.path.dirname(YAM_URDF)
def load(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    if 84 + 50 * n == len(b):
        a = np.frombuffer(b, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
        return a["v"].reshape(-1, 3).astype(float)
    pts = [list(map(float, l.split()[1:4])) for l in b.decode(errors="ignore").splitlines() if l.strip().startswith("vertex")]
    return np.array(pts)
out = {}
for jn, ln in (("joint7", "tip_left"), ("joint8", "tip_right")):
    j = [x for x in root.findall("joint") if x.get("name") == jn][0]
    o = j.find("origin").attrib
    Rj = rpy_matrix([float(v) for v in o["rpy"].split()]); tj = np.array([float(v) for v in o["xyz"].split()])
    link = [x for x in root.findall("link") if x.get("name") == ln][0]
    pts = []
    for col in link.findall("collision"):
        co = col.find("origin").attrib
        Rc = rpy_matrix([float(v) for v in co.get("rpy", "0 0 0").split()]); tc = np.array([float(v) for v in co["xyz"].split()])
        f = col.find("geometry").find("mesh").get("filename")
        v = load(os.path.join(base, f))
        pts.append((v @ Rc.T + tc) @ Rj.T + tj)
    out[ln] = pts
    allp = np.vstack(pts)
    print(ln, "pieces", len(pts), "bounds (gripper frame, finger closed)", allp.min(0).round(4), allp.max(0).round(4))
TCPZ = 0.134
# inner face profile of each finger: for slices along z (approach) near the tip, the extent in x (closing) and y (width)
for ln in out:
    allp = np.vstack(out[ln])
    print("==", ln, " slice: mm past TCP | x range mm | y range mm")
    for z0 in np.arange(0.016, -0.030, -0.002):
        m = (allp[:, 2] > TCPZ + z0 - 0.001) & (allp[:, 2] <= TCPZ + z0 + 0.001)
        if m.sum() == 0:
            print(f"  {1000*z0:6.1f}  (no vertices)"); continue
        p = allp[m]
        print(f"  {1000*z0:6.1f}  x [{1000*p[:,0].min():7.2f}, {1000*p[:,0].max():7.2f}]  y [{1000*p[:,1].min():7.2f}, {1000*p[:,1].max():7.2f}]  n={m.sum()}")
