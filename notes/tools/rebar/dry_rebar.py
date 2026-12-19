"""Dry run of the rebar-cap demo on the Mac: the whole plan with ideal tracking. IK errors, joint room, and the least
clearances between the two arms, the right hand and the table, the board and bars, and every cap it is not holding;
and between the cap it carries and the bars and the other caps."""
import math, os, sys
import numpy as np
TASK = "/Users/felixwang1020/wt-rebar/tasks/cap-exposed-rebar-stubs"
T_ = "/Users/felixwang1020/benchmark-tasks/notes/tools"
for p in (TASK, T_, T_ + "/clog", T_ + "/shade"):
    sys.path.insert(0, p)
import armgeo as A
import dense as DN
from yam_arena import ik, station, task_file


def box_pts(K, boxes, n=4):
    out = []
    g = np.linspace(-0.5, 0.5, n)
    for b in boxes:
        c, r, s = b[0], b[1], b[2]
        for x in g:
            for y in g:
                for z in g:
                    out.append(c + r @ (np.array([x, y, z]) * s))
    return np.array(out)


def main(lot, mode):
    os.environ["REBAR_LOT"] = lot
    for m in ("task", "demo", "rebarkit"):
        sys.modules.pop(m, None)
    T = task_file.load(TASK + "/task.py").module
    K = T.K
    import demo as D
    left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    D.TOOLROT["left"], D.TOOLROT["right"] = left.rot.copy(), right.rot.copy()
    top = np.array([0, 0, T.TOP])
    poses = {c: T.cap_start(c) for c in T.CAPS}
    mposes = {m: T.mushroom_start(m) for m in T.MUSHROOMS}
    cap_local = box_pts(K, K.cap_boxes())
    jobs = D.plan(T, mode) if mode != "still" else []
    held, ji, grasp = None, -1, None
    step, room, big = 0, 9.0, 0.0
    qprev = right.q.copy()
    worst = {k: (9.0, 0, "") for k in ("arms", "table", "hand-board/bars", "hand-other caps", "hand-caps still lying", "hand-own cap top(body)", "carried-bars", "carried-caps")}
    taken = set()
    log = []
    closed_prev = False
    for _ in D.script(T, left, right, mode, idle_s=2):
        step += 1
        D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
        D.TOOLROT["left"], D.TOOLROT["right"] = left.rot.copy(), right.rot.copy()
        room = min(room, float(np.minimum(right.q - ik.LOWER, ik.UPPER - right.q).min()))
        big = max(big, float(np.abs(right.q - qprev).max())); qprev = right.q.copy()
        closed = right.grip < 0.45
        if closed and not closed_prev:                       # took the next cap: it now follows the hand
            ji += 1
            name = jobs[ji][0]
            pos, quat = (mposes if name.startswith("mush") else poses)[name]
            Rc = K._rotation(quat)
            grasp = (name, right.rot.T @ Rc, right.rot.T @ (np.asarray(pos) - right.pos))
            held = name
            taken.add(name)
        if not closed and closed_prev and held:              # let go: it stays where it is
            name, Rrel, prel = grasp
            Rc = right.rot @ Rrel
            (mposes if name.startswith("mush") else poses)[name] = (right.pos + right.rot @ prel, K._quat(Rc))
            held = None
        closed_prev = closed
        if held:
            name, Rrel, prel = grasp
            (mposes if name.startswith("mush") else poses)[name] = (right.pos + right.rot @ prel, K._quat(right.rot @ Rrel))
        if step % 3:
            continue
        pl, pr = A.arm_points("left", left.q, left.grip), A.arm_points("right", right.q, right.grip)
        dn = DN.hand_points("right", right.q, right.grip)
        hand = np.vstack(list(dn.values()))
        arm = np.vstack(list(pr.values()))
        dd, na, nb = A.closest(pl, pr)
        # board and bars
        fb = [K._obb(arm - [T.BOARD_X, 0, T.TOP + K.BOARD[2] / 2], np.zeros(3), np.eye(3), K.BOARD).min()]
        for y in T.BAR_Y:
            fb.append(K._obb(arm - [T.BOARD_X, y, T.TOP + T.BAR_TOP / 2], np.zeros(3), np.eye(3), (2 * K.BAR_R, 2 * K.BAR_R, T.BAR_TOP)).min())
        others = [K.cap_distance(arm, *poses[c]) for c in T.CAPS if c != held] + [K.mushroom_distance(arm, *mposes[m]) for m in T.MUSHROOMS if m != held]
        checks = {"arms": (dd, f"{na}/{nb}"), "table": (arm[:, 2].min() - T.TOP, ""), "hand-board/bars": (min(fb), ""), "hand-other caps": (min(others), "")}
        lying = [c for c in ("cap_a", "cap_b") if c not in taken] + [m for m in T.MUSHROOMS if m not in taken]
        if lying and not (not closed and right.pos[2] - T.TOP < 0.06):      # not while it is reaching for one of them
            checks["hand-caps still lying"] = (min(K.cap_distance(arm, *poses[c]) if c.startswith("cap") else K.mushroom_distance(arm, *mposes[c]) for c in lying), "")
        if held and not held.startswith("mush"):
            cp, cq = poses[held]
            # the hand against the carried cap's square top only (the fingers are on its neck)
            Rc = K._rotation(cq)
            c0, r0, s0, _ = K.cap_boxes()[0]
            checks["hand-own cap top(body)"] = (K._obb((dn["gripper"] - cp) @ Rc, c0, r0, s0).min(), "")
            world = cap_local @ Rc.T + cp
            bars = min(K._obb(world - [T.BOARD_X, y, T.TOP + T.BAR_TOP / 2], np.zeros(3), np.eye(3), (2 * K.BAR_R, 2 * K.BAR_R, T.BAR_TOP)).min() for y in T.BAR_Y)
            # the carried cap may touch only the bar it is being put on, from inside: skip the check once over it
            target = T.bar_tip(jobs[ji][1])
            if np.hypot(*(right.pos[:2] - target[:2])) > 0.03:
                checks["carried-bars"] = (bars, "")
            oc = [K.cap_distance(world, *poses[c]) for c in T.CAPS if c != held]
            checks["carried-caps"] = (min(oc), "")
        for k, (v, why) in checks.items():
            if v < worst[k][0]:
                worst[k] = (float(v), step, why)
        if step % 60 == 0:
            log.append(f"  step {step:4d} R {np.round(right.pos - top, 3)} lean {math.degrees(math.acos(-right.rot[2, 2])):.0f} g {right.grip:.2f} arms {1000*dd:.0f} mm held {held}")
    print(f"lot {lot} {mode}: jobs {jobs}")
    print("\n".join(log[::2]))
    print(f"  steps {step} ({step/20:.1f} s); worst IK mm {right.worst_mm:.2f} deg {right.worst_deg:.2f}; biggest joint step {math.degrees(big):.1f} deg; least joint room {math.degrees(room):.1f} deg")
    print("  least clearances (mm, step):", {k: (round(v[0] * 1000, 1), v[1], v[2]) for k, v in worst.items()})
    for c in T.CAPS:
        f = [T.cap_on_bar(*poses[c], i) for i in range(3)]
        on = [i for i, x in enumerate(f) if x["on"]]
        if on:
            x = f[on[0]]
            print(f"  {c} ends on bar {on[0]}: depth {1000*x['depth']:.1f} mm tilt {x['tilt']:.1f} off {1000*x['off']:.1f} seated {x['seated']}")


if __name__ == "__main__":
    for lot in (sys.argv[1] if len(sys.argv) > 1 else "AB"):
        for mode in (sys.argv[2:] or ["full"]):
            main(lot, mode)
