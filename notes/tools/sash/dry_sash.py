"""Offline dry run of demo.py's script: solve each hand's first fork pose (prints START_Q), then step the script with
the stock IK and check IK error, joint room and clearance of both arms (dense points on fingers and gripper, mesh
points on the other links) from the sash (at the commanded tilt), the frame, the block and the table.
    PYTHONPATH=<yampkg> uv run --offline --python 3.12 --with numpy python dry_sash.py [mode] [--seed-only]"""
import math, sys, json, re
import numpy as np
TOOLS = "/Users/felixwang1020/benchmark-tasks/notes/tools"
TASK = "/Users/felixwang1020/wt-sash/tasks/tilt-window-sash-back-in"
sys.path[:0] = [TOOLS, TOOLS + "/clog", TOOLS + "/shade", TASK]
import fastik as F, armgeo as A, dense as D
import task as T, demo as M
from yam_arena import ik
from yam_arena.task_file import TABLE_TOP
TOP = TABLE_TOP["station"]
mode = next((a for a in sys.argv[1:] if not a.startswith("--")), "full")
piv = np.array(T.PIVOT)

def seed_q():
    out = {}
    for name, side in (("left", 1), ("right", -1)):
        p, R = M.fork(piv, side, T.START_TILT, M.opening(T.START_TILT), **M.WAY_IN)
        r = F.reach(name, p - np.array([0, 0, TOP]), R)
        assert r[0] < 1 and r[1] < 1, (name, r[:3])
        out[name] = [round(float(v), 4) for v in r[3]]
        print(name, "way-in pose: err mm %.2f rot %.2f room %.2f" % r[:3], out[name])
    return out

Q = seed_q()
if "--seed-only" in sys.argv:
    print("START_Q =", json.dumps(Q)); sys.exit()
M.START_Q.clear(); M.START_Q.update({k: list(v) for k, v in Q.items()})
print('START_QS[%r] =' % T.LOT, json.dumps(Q))

def boxes_world(specs, pos, rot):
    out = []
    for b in specs:
        c, size = np.array(b[0]), np.array(b[1]); yaw = b[3] if len(b) > 3 and b[3] else 0.0
        Rz = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
        out.append((pos + rot @ c, rot @ Rz, size / 2))
    return out

def depth(points, box):
    """Signed distance of points from a box (negative inside)."""
    c, Rb, h = box
    loc = (points - c) @ Rb
    q = np.abs(loc) - h
    outside = np.linalg.norm(np.maximum(q, 0), axis=1)
    inside = np.minimum(q.max(axis=1), 0)
    return outside + inside

FRAME = boxes_world(T.FRAME_BOXES, piv, np.eye(3))
BLOCK = [(np.array(T.BLOCK[0]), np.eye(3), np.array(T.BLOCK[1]) / 2)]
SLIDERS = [b for sl in T.SASH.sliders for b in sl.boxes]

class Ctx:
    def __init__(self):
        from yam_arena import station
        self.left = M.Arm("left", station.BASES["left"]); self.right = M.Arm("right", station.BASES["right"]); self.sash_tilt = None

def arm_pts(name, q, grip):
    pts = A.arm_points(name, q, grip)
    pts = dict(pts)
    for k, v in D.hand_points(name, q, grip).items():
        pts["dense_" + k] = v
    return pts

ctx = Ctx(); gen = M.script(T, ctx, mode); step = 0; worst = {}; log = []
tilt_cmd = T.START_TILT
import inspect
for _ in gen:
    step += 1
    if step % 2: continue
    lp = ctx.left.pos
    tilt = ctx.sash_tilt
    past = min((np.linalg.norm(M.fork(piv, 1, t, 0.05)[0] - lp), t) for t in np.radians(np.arange(-9, 0.01, 0.5)))
    if tilt == 0.0 and past[0] < 0.004 and past[1] < 0: tilt = past[1]   # hand commanded past upright
    sash_tilt = max(tilt, 0.0)
    SASH = boxes_world(T.SASH.boxes, piv, M._rot_y(-sash_tilt))
    for arm in (ctx.left, ctx.right):
        room = float(np.minimum(arm.q - ik.LOWER, ik.UPPER - arm.q).min())
        pts = arm_pts(arm.name, arm.q, arm.grip)
        for link, P in pts.items():
            if link == "link2": continue
            for label, bxs in (("sash", SASH), ("frame", FRAME), ("block", BLOCK)):
                d = min(float(depth(P, b).min()) for b in bxs)
                if tilt is not None and tilt < 0: label += "(past upright)"
                key = (arm.name, label)
                if key not in worst or d < worst[key][0]: worst[key] = (d, step, link, None if tilt is None else round(math.degrees(tilt), 1))
            z = float(P[:, 2].min() - TOP); key = (arm.name, "table")
            if key not in worst or z < worst[key][0]: worst[key] = (z, step, link, None)
        key = (arm.name, "room")
        if key not in worst or room < worst[key][0]: worst[key] = (room, step, "", None)
    a, b = arm_pts("left", ctx.left.q, ctx.left.grip), arm_pts("right", ctx.right.q, ctx.right.grip)
    d = A.closest({k: v for k, v in a.items() if not k.startswith("dense")}, {k: v for k, v in b.items() if not k.startswith("dense")})[0]
    if ("arms", "") not in worst or d < worst[("arms", "")][0]: worst[("arms", "")] = (d, step, "", None)
print("steps", step, "worst IK mm", round(ctx.left.worst_mm, 2), round(ctx.right.worst_mm, 2))
for k in sorted(worst): print(f"  {k[0]:5s} {k[1]:6s} min {1000*worst[k][0]:8.1f} mm (rad for room) at step {worst[k][1]} {worst[k][2]} tilt {worst[k][3]}")
