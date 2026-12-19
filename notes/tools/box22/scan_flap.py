"""Scan hand attitudes for folding a lid side flap while the lid lies flat: reach along the sweep, and the arm's real
meshes clear of the box (locked, lid flat). Usage (task folder): python scan_flap.py"""
import math, sys, itertools
import numpy as np
sys.path.insert(0, "."); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as A
from yam_arena import task_file
import demo as D
T = task_file.load("task.py").module; K = T.K
c = T.blank_pos()
LOCK = {"wall_l": 90, "wall_r": 90, "tab_l": 90, "tab_r": 90, "front": 90, "cap": 90, "leaf": 90}
def dist(pts, name, pose):
    R, p = pose
    local = (pts - p) @ np.asarray(R, float) + K.ORIGIN[name]
    best = np.full(len(pts), 9.0)
    for cc, sz in K.BOXES[name]:
        d = np.abs(local - np.array(cc)) - np.array(sz) / 2
        best = np.minimum(best, np.linalg.norm(np.maximum(d, 0.0), axis=1))
    return float(best.min())
arm, s = "left", 1.0
out = []
for at, R_, th, ph in itertools.product((0.030, 0.080, 0.130), (0.042,), (35, 50, 65), (30, 50, 70, 90)):
    D.FLAP_AT, D.FLAP_R = at, R_
    fn = D.lid_flap_path(T, s)
    t_, p_ = math.radians(th), math.radians(ph)
    a = np.array([math.sin(t_) * math.cos(p_), -s * math.sin(t_) * math.sin(p_), -math.cos(t_)])
    # closing choices: the two directions perpendicular to a (in the flap's fold plane first)
    c1 = np.cross(a, [1.0, 0.0, 0.0]); c1 /= np.linalg.norm(c1)
    c2 = np.cross(a, c1)
    for cname, cl in (("fold", c1), ("-fold", -c1), ("along", c2), ("-along", -c2)):
        Rm = F.frame(tuple(a), tuple(cl))
        worst_room, worst_clear, why, okk = 9.0, 9.0, "", True
        seed = None
        for deg in (-8.0, 30.0, 60.0, 100.0):
            end = fn(deg)
            r = F.reach(arm, end - np.array([0, 0, T.TOP]) - D.TIP * a, Rm)
            if not F.ok(r, 0.05):
                okk = False; break
            worst_room = min(worst_room, r[2])
            poses = K.fk({**LOCK, "back": 90.0, "lid": -(90.0 + D.TRAIL), "flap_l": max(deg, 0.0)})
            pts = A.arm_points(arm, r[3], 0.0)
            for link, p in pts.items():
                for panel in K.ORDER:
                    if link.startswith("tip") and panel == "flap_l" and deg > -8.0:
                        continue
                    d = dist(p - c, panel, poses[panel])
                    if d < worst_clear:
                        worst_clear, why = d, f"{link}>{panel}@{deg:.0f}"
        if okk:
            out.append((round(1000 * worst_clear, 1), round(worst_room, 2), at, R_, th, ph, cname, why))
out.sort(reverse=True)
for o in out[:25]: print(o)
print(len(out), "reachable")
