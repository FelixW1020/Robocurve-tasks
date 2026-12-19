"""How hard can a YAM arm push on the lock rod's handle?  Static limit from the actuators' effort limits (27 N m joints
1-3, 7 N m joints 4-6), with the arm's own weight taken off, at the grip poses of the handle's last degrees."""
import math, os, sys, xml.etree.ElementTree as ET
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from yam_arena import YAM_URDF, task_file
from yam_arena.urdf import rpy_matrix
LIM = np.array([27.0, 27.0, 27.0, 7.0, 7.0, 7.0]); KST = np.array([80.0, 80, 80, 10, 10, 10])
root = ET.parse(YAM_URDF).getroot()
INERT = {}
for l in root.findall("link"):
    i = l.find("inertial")
    if i is None: continue
    m = float(i.find("mass").get("value")); o = i.find("origin")
    xyz = np.array([float(v) for v in (o.get("xyz", "0 0 0") if o is not None else "0 0 0").split()])
    INERT[l.get("name")] = (m, xyz)
JOINTS = {j.get("name"): (j.find("parent").get("link"), j.find("child").get("link")) for j in root.findall("joint")}
def gravity_torques(q, base):
    """Torque each arm joint must supply to hold the arm still (N m)."""
    p, R, axes, origins, frames = F.fk(q, base, links=True)
    # frames[name] is the frame AFTER joint `name`; its child link sits in that frame
    coms = []
    for name, T in frames.items():
        child = JOINTS[name][1]
        if child in INERT:
            m, c = INERT[child]; coms.append((m, T[:3, :3] @ c + T[:3, 3], name))
    order = [n for n in frames]
    tg = np.zeros(6)
    for i, (ax, o) in enumerate(zip(axes, origins)):
        jn = F.ARM_JOINTS[i] if hasattr(F, "ARM_JOINTS") else None
        for m, c, name in coms:
            # only links after joint i: those whose frame index is >= joint i's
            if order.index(name) >= order.index(list(F.QIDX)[i]):
                tg[i] += np.dot(ax, np.cross(c - o, np.array([0, 0, -9.81 * m])))
    return -tg   # torque to supply = minus gravity's torque
def max_force(q, base, d):
    p, R, axes, origins = F.fk(q, base)
    a = np.array([np.dot(np.cross(ax, p - o), d) for ax, o in zip(axes, origins)])   # torque per newton along d
    g = gravity_torques(q, base)
    s = np.inf; who = -1
    for i in range(6):
        if abs(a[i]) < 1e-9: continue
        cand = max((LIM[i] - g[i]) / a[i], (-LIM[i] - g[i]) / a[i])
        if cand < s: s, who = cand, i
    return s, who, a, g
if __name__ == "__main__":
    print("masses", {k: round(v[0], 3) for k, v in INERT.items()}, "total", round(sum(v[0] for v in INERT.values()), 2))
    TASK = "/Users/felixwang1020/wt-door22/tasks/lock-a-trailer-doors-lock-rod/task.py"
    for lot in ("A", "B"):
        os.environ["DOOR_LOT"] = lot
        T = task_file.load(TASK).module; K = T.K
        d0 = np.array([T.ORIGIN[0], T.ORIGIN[1], 0.0])
        print("== layout", lot)
        for arm, levers in (("left", (0.17, 0.20, 0.24)), ("right", (0.24, 0.27, 0.33))):
            base = F.BASES[arm]
            for lever in levers:
                row = []
                for th in (30, 15, 8, 0):
                    p, a, up, along = K.grip_pose(d0, th, 0.0, lever)
                    # direction the grip point moves when the handle goes toward locked: finite difference
                    p2 = K.grip_pose(d0, th - 1.0, 0.0, lever)[0]; d = (p2 - p); d /= np.linalg.norm(d)
                    best = None
                    for sign in (1, -1):
                        for appr in (a, np.array([1.0, 0, 0]), (a + np.array([1.0, 0, 0])) / np.linalg.norm(a + np.array([1.0, 0, 0]))):
                            try: Rr = F.frame(appr, sign * up)
                            except Exception: continue
                            for r in F.reach(arm, p, Rr, all_=True):
                                if not F.ok(r, 0.05): continue
                                q = r[3]
                                s, who, av, g = max_force(q, base, d)
                                su, whou, _, _ = max_force(q, base, np.array([0, 0, 1.0]))
                                if best is None or s > best[0]: best = (s, who, su, whou, r[2], g)
                    row.append("th%2d: " % th + ("%5.1f N (j%d) lift %4.1f N room %.2f" % (best[0], best[1] + 1, best[2], best[4]) if best else "no pose"))
                print(f"  {arm} lever {lever:.2f}: " + " | ".join(row))
