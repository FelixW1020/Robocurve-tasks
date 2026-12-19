"""Play the box demo's script without the simulator and report, for given fold states of the box, how close each arm
link's real collision mesh comes to each panel. Usage (task folder): python clear_box.py <mode> <every> <state>[,<state>...]
States: flat (blank flat), locked (lock made, lid flat, flaps flat), flaps (same, lid flaps at 100), up<b> (back wall up,
lid b degrees above level, flaps 100), shut."""
import math, os, sys
import numpy as np
sys.path.insert(0, ".")
from yam_arena import ik, station, task_file
import demo as D
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import armgeo as A

mode, every, names = sys.argv[1], int(sys.argv[2]), sys.argv[3].split(",")
lo, hi = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (0, 10 ** 9)
T = task_file.load("task.py").module; K = T.K
LOCK = {"wall_l": 90, "wall_r": 90, "tab_l": 90, "tab_r": 90, "front": 90, "cap": 90, "leaf": 90}
def state(n):
    if n == "flat": return {}
    if n == "locked": return dict(LOCK)
    if n == "flaps": return {**LOCK, "flap_l": 100, "flap_r": 100}
    if n.startswith("up"): return {**LOCK, "flap_l": 100, "flap_r": 100, "back": 90, "lid": 90 - float(n[2:])}
    if n == "shut": return {**LOCK, "flap_l": 90, "flap_r": 90, "back": 90, "lid": 90, "flap_f": 90}
    if n == "wl": return {"wall_l": 92.0, "tab_l": 80.0}
    if n.startswith("walls"): return {"wall_l": float(n[5:]), "wall_r": float(n[5:])}
    if n.startswith("bk"):
        th = float(n[2:]); tr = math.degrees(math.asin(min(1.0, K.H * math.sin(math.radians(th)) / K.LID_L)))
        return {"back": th, "lid": -(th + tr)}
    if n.startswith("lf"):          # locked, back wall up th, lid b degrees above level (default trailing), side flaps up
        parts = n[2:].split("_"); th = float(parts[0])
        tr = math.degrees(math.asin(min(1.0, K.H * math.sin(math.radians(th)) / K.LID_L)))
        b = float(parts[1]) if len(parts) > 1 else -tr
        return {**LOCK, "back": th, "lid": -(th - b), "flap_l": 100, "flap_r": 100}
    if n.startswith("sh"):          # shut, the back wall leaning at th
        th = float(n[2:]); return {**LOCK, "flap_l": 90, "flap_r": 90, "back": th, "lid": 180.0 - th, "flap_f": 90}
    if n.startswith("lk"):
        th = float(n[2:]); tr = math.degrees(math.asin(min(1.0, K.H * math.sin(math.radians(th)) / K.LID_L)))
        return {**LOCK, "back": th, "lid": -(th + tr)}
    raise SystemExit(n)
POSES = {n: K.fk(state(n)) for n in names}
def dist(pts, name, pose):
    R, p = pose
    local = (pts - p) @ np.asarray(R, float) + K.ORIGIN[name]
    best = np.full(len(pts), 9.0)
    for c, sz in K.BOXES[name]:
        d = np.abs(local - np.array(c)) - np.array(sz) / 2
        best = np.minimum(best, np.linalg.norm(np.maximum(d, 0.0), axis=1))
    return float(best.min())
left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
def sync():
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    D.ROT["left"], D.ROT["right"] = left.rot.copy(), right.rot.copy()
sync(); step = 0; c = T.blank_pos()
for _ in D.script(T, left, right, mode, idle_s=5):
    step += 1; sync()
    if step % every or not (lo <= step <= hi): continue
    row = [f"{step:5d}"]
    for h in (left, right):
        pts = A.arm_points(h.name, h.q, h.grip)
        tip = [round(1000 * float(v)) for v in h.pos + D.TIP * h.rot[:, 2] - c + [-K.XF, 0, 0]]
        cell = [f"{h.name[0].upper()}{tip}"]
        for n in names:
            near = []
            for link, p in pts.items():
                for panel in K.ORDER:
                    d = dist(p - c, panel, POSES[n][panel])
                    if d < 0.004: near.append((round(1000 * d, 1), link.replace("tip_", "t").replace("gripper", "grip"), panel))
            near.sort()
            cell.append(n + ":" + (" ".join(f"{l}>{p}" + ("" if d == 0 else f"({d})") for d, l, p in near[:5]) or "-"))
        row.append(" ".join(cell))
    print(" | ".join(row))
