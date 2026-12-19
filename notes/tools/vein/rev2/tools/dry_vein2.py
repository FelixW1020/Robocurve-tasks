"""Play the demo's script without the simulator: IK error, joint room, arm-to-arm clearance, clearance to the training
arm, the needle's distance from the right gripper, and what the needle rule makes of the commanded path (the holder
taken as rigid in the left hand from the moment it closes)."""
import math, os, sys
import numpy as np
sys.path.insert(0, ".")
from yam_arena import ik, station, task_file
import demo as D
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import armgeo as A

mode = sys.argv[1] if len(sys.argv) > 1 else "full"
T = task_file.load("task.py").module
K = T.K
left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
room = {"left": (9.0, 0), "right": (9.0, 0)}
arms = (9.0, 0, None, None); low = (9.0, 0); step = 0; skinL = (9.0, 0); skinR = (9.0, 0); near = (9.0, 0)
stick = K.Stick(); origin = T.arm_pos(); held = False; log = []
def _dry_push(T_, left_, bias, rot, deg, goal, note):
    n_ = rot[:, 1]
    skin_ = T_.arm_pos() + (0.0, 0.0, K.SKIN_H)
    for k in range(1, 61):
        left_._solve(D.tool_for_tip(T_, skin_ + (-D.SHORT + (D.SHORT + goal) * k / 60) * n_, rot) + bias, rot)
        yield
D.push_in = _dry_push
for _ in D.script(T, left, right, mode, idle_s=3):
    step += 1
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    for h in (left, right):
        r = float(np.minimum(h.q - ik.LOWER, ik.UPPER - h.q).min())
        if r < room[h.name][0]:
            room[h.name] = (r, step)
    a, b = A.arm_points("left", left.q, left.grip), A.arm_points("right", right.q, right.grip)
    if left.grip < D.gap(D.SQUEEZE) + 0.02:
        held = True
    if step % 2 == 0:
        d = A.closest(a, b)
        if d[0] < arms[0]:
            arms = (d[0], step, d[1], d[2])
        allp = np.vstack(list(a.values()) + list(b.values()))
        z = float(allp[:, 2].min()) - T.TOP
        if z < low[0]:
            low = (z, step)
        dl = float(K.arm_distance(np.vstack(list(a.values())) - origin).min())
        dr = float(K.arm_distance(np.vstack(list(b.values())) - origin).min())
        if dl < skinL[0]: skinL = (dl, step)
        if dr < skinR[0]: skinR = (dr, step)
    if held:
        n, up = left.rot[:, 1], -left.rot[:, 2]
        c = left.pos - D.GRIP_AT[0] * n - D.GRIP_AT[1] * up
        tip, base = c + K.TIP_Y * n - origin, c + K.HUB_Y * n - origin
        rp = np.vstack([b["tip_left"], b["tip_right"], b["gripper"]]) - origin
        anch = True
        stick.step(tip, n, up, anch)
        g = T._segment_gap(rp, base, tip)
        if g < near[0]: near = (g, step)
        if step % 20 == 0 or stick.state == "in":
            log.append((step, stick.state, round(1000 * stick.depth, 2), round(stick.angle, 1), anch, stick.in_vein, stick.through, stick.why))
print("mode", mode, "lot", T.LOT, "steps", step, "worst IK mm/deg", {h.name: (round(h.worst_mm, 2), round(h.worst_deg, 2)) for h in (left, right)})
print("least joint room", {k: (round(v[0], 3), v[1]) for k, v in room.items()})
print("arms closest", round(arms[0], 3), "at step", arms[1], arms[2], arms[3], "; lowest arm point above table", round(low[0], 3), "at", low[1])
print("left arm to training arm", round(skinL[0], 4), "at", skinL[1], "; right arm to training arm", round(skinR[0], 4), "at", skinR[1])
print("needle to right gripper", round(near[0], 3), "at", near[1])
print("stick:", stick.state, "good", stick.good, stick.why, "reached", stick.reached, "held", stick.held, "kept", stick.kept, "in vein", stick.in_vein, "through", stick.through, "depth mm", round(1000 * stick.depth, 2))
for l in log[-6:]:
    print("  ", l)
