"""Where can the left hand wait (level, pointing to the right) with room at its joints and clear of the right arm while
the right hand takes any ball, holds one up at the drop spot, or is over the bin?"""
import math, os, sys
import numpy as np
task_dir = os.path.expanduser("~/wt-ball/tasks/find-the-dead-tennis-balls-by-their-bounce")
sys.path.insert(0, task_dir)
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as A
from yam_arena import ik, station, task_file
import demo as Dm
T = task_file.load(os.path.join(task_dir, "task.py")).module
K = T.K
A.PTS = {n: v[::3] for n, v in A.PTS.items()}
left, right = Dm.Hand("left", station.BASES["left"]), Dm.Hand("right", station.BASES["right"])
p = Dm.plan(T)
take_rot = Dm.way_round(right, p["slots"][1], Dm.frame((0, 0, -1.0), (0, 1.0, 0)))
hold_rot = Dm.leaning(Dm.R_HEAD, Dm.R_LEAN)
if np.trace(hold_rot.T @ take_rot) < np.trace((hold_rot @ Dm.HALF_TURN).T @ take_rot): hold_rot = hold_rot @ Dm.HALF_TURN
bin_rot = Dm.leaning(0.0, 30.0)
if np.trace(bin_rot.T @ take_rot) < np.trace((bin_rot @ Dm.HALF_TURN).T @ take_rot): bin_rot = bin_rot @ Dm.HALF_TURN
rposes = {}
for k in range(4):
    for tag, dz in (("at", 0.0), ("up", Dm.LIFT)):
        q, room, ok = Dm.best_ik(right, p["slots"][k] + dz * Dm.UP, take_rot)
        rposes[f"take{k}{tag}"] = (q, ok, room)
q, room, ok = Dm.best_ik(right, p["hold"], hold_rot); rposes["hold"] = (q, ok, room)
q, room, ok = Dm.best_ik(right, p["over_bin"], bin_rot); rposes["bin"] = (q, ok, room)
q, room, ok = Dm.best_ik(right, p["spot"] + K.BALL_R * Dm.UP, take_rot); rposes["table"] = (q, ok, room)
print({k: (bool(v[1]), round(math.degrees(v[2]))) for k, v in rposes.items()})
rpts = {k: A.arm_points("right", v[0], 0.95) for k, v in rposes.items()}
ring_rot = Dm.way_round(left, p["ring"], p["ring_rot"])
spot = p["spot"] - [0, 0, T.TOP]
print("ring at", np.round(p["ring"] - [0, 0, T.TOP], 3))
for head in (-90.0, -60.0):
    rot0 = Dm.leaning(head, 90.0)
    for dx, dy, dz in [(0, 0.13, 0), (0, 0.20, 0), (0, 0.30, 0), (0, 0.20, 0.10), (0, 0.13, 0.15), (0, 0.0, 0.20), (-0.10, 0.20, 0.05), (-0.15, 0.25, 0.10),
                       (-0.20, 0.30, 0.05), (0.08, 0.20, 0.10), (0.10, 0.10, 0.15), (0.0, 0.10, 0.22), (-0.10, 0.10, 0.25), (0.05, 0.30, 0.15)]:
        pos = p["ring"] + np.array([dx, dy, dz])
        best = None
        for rot in (rot0, rot0 @ Dm.HALF_TURN):
            q, room, ok = Dm.best_ik(left, pos, rot)
            if ok and (best is None or room > best[1]): best = (q, room)
        if best is None:
            print(f"head {head:+.0f} wait +({dx:+.2f},{dy:+.2f},{dz:+.2f}): no"); continue
        lp = A.arm_points("left", best[0], 0.95)
        ds = {k: A.closest(lp, v)[0] for k, v in rpts.items()}
        worst = min(ds, key=ds.get)
        print(f"head {head:+.0f} wait +({dx:+.2f},{dy:+.2f},{dz:+.2f}) = {np.round(pos - [0,0,T.TOP], 2)} room {math.degrees(best[1]):5.1f}  nearest right arm {1000*ds[worst]:5.0f} mm at {worst}; " +
              " ".join(f"{k}:{1000*v:.0f}" for k, v in ds.items()))
