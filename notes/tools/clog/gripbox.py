import re, struct, sys, math
import numpy as np
root = sys.argv[1]
t = open(root + "/yam_arm.urdf").read()
def rpy(r, p, y):
    cr, sr, cp, sp, cy, sy = math.cos(r), math.sin(r), math.cos(p), math.sin(p), math.cos(y), math.sin(y)
    return np.array([[cy*cp, cy*sp*sr - sy*cr, cy*sp*cr + sy*sr], [sy*cp, sy*sp*sr + cy*cr, sy*sp*cr - cy*sr], [-sp, cp*sr, cp*cr]])
def stl(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50*n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return a["v"].reshape(-1, 3).astype(float)
def link_pts(name):
    m = re.search(r'<link name="%s">(.*?)</link>' % name, t, re.S)
    out = []
    for c in re.findall(r"<collision.*?</collision>", m.group(1), re.S):
        o = re.search(r'origin xyz="([^"]+)" rpy="([^"]+)"', c)
        f = re.search(r'filename="([^"]+)"', c).group(1)
        xyz = np.array([float(v) for v in o.group(1).split()]); R = rpy(*[float(v) for v in o.group(2).split()])
        out.append(stl(root + "/" + f) @ R.T + xyz)
    return np.vstack(out)
def joint(name):
    m = re.search(r'<joint name="%s".*?</joint>' % name, t, re.S).group(0)
    o = re.search(r'origin xyz="([^"]+)" rpy="([^"]+)"', m)
    ax = np.array([float(v) for v in re.search(r'axis xyz="([^"]+)"', m).group(1).split()])
    return np.array([float(v) for v in o.group(1).split()]), rpy(*[float(v) for v in o.group(2).split()]), ax
TCP = np.array([0, 0, 0.134])
g = link_pts("gripper") - TCP
print("gripper housing in tool frame (x closing?, y, z approach):", np.round(g.min(0), 3), np.round(g.max(0), 3))
for nm, jn in (("tip_left", "joint7"), ("tip_right", "joint8")):
    p, R, ax = joint(jn)
    for q in (0.0, -0.04695):
        pts = (link_pts(nm) + ax * q) @ R.T + p - TCP
        print(nm, "q", q, np.round(pts.min(0), 3), np.round(pts.max(0), 3))
# slices of the housing along z (approach): extents in x,y per 2 cm
for z0 in np.arange(-0.16, 0.0, 0.02):
    s = g[(g[:, 2] >= z0) & (g[:, 2] < z0 + 0.02)]
    if len(s): print("housing z %.2f..%.2f  x %.3f..%.3f  y %.3f..%.3f" % (z0, z0 + 0.02, s[:, 0].min(), s[:, 0].max(), s[:, 1].min(), s[:, 1].max()))
p, R, ax = joint("joint7")
tl = (link_pts("tip_left")) @ R.T + p - TCP
for z0 in np.arange(-0.09, 0.015, 0.01):
    s = tl[(tl[:, 2] >= z0) & (tl[:, 2] < z0 + 0.01)]
    if len(s): print("tip_left(closed) z %.2f..%.2f  x %.3f..%.3f  y %.3f..%.3f" % (z0, z0 + 0.01, s[:, 0].min(), s[:, 0].max(), s[:, 1].min(), s[:, 1].max()))
