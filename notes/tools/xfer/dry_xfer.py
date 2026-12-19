"""Play the transfer-forceps demo's arm plan offline with idealised objects and feed the task's own record.

    PYTHONPATH=<yam_arena copy> uv run --offline --python 3.12 --with numpy python dry_xfer.py <task dir> [mode] [lot]

The forceps follow the right hand rigidly once its pads have closed on them; a cup follows the tips while they are
squeezed. Reports the score, what got contaminated and when, the worst IK error and the arm's least margin in front
of the sterile areas. It cannot check contacts, grips or slipping.
"""
import math, os, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")

def main():
    task_dir = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "full"
    if len(sys.argv) > 3:
        os.environ["XFER_LOT"] = sys.argv[3]
    sys.path.insert(0, task_dir)
    import fastik as F
    import armgeo as A
    from yam_arena import station, task_file
    T = task_file.load(os.path.join(task_dir, "task.py")).module
    K = T.K
    import demo as D
    left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    gen = D.script(T, left, right, mode, idle_s=5.0)
    s = T.new_state()
    half = K.F_ANGLE / 2
    tail = T.tail_start()
    fa = (tail.copy(), K.turn_z(half)); fb = (tail.copy(), K.turn_z(-half))
    cups = {n: (T.cup_start(i), (0, 0, 0, 1.0)) for i, n in enumerate(T.CUPS)}
    held, carried, rel = False, None, None
    lever = K.F_LEN - D.PINCH
    front_margin, steps, log = 9.0, 0, []
    pads_hold = D.pads_for(K, D.TIPS_HOLD) + 0.0015
    while True:
        try:
            next(gen)
        except StopIteration:
            break
        steps += 1
        D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
        pad_gap = right.grip * D.FULL_OPEN
        if mode != "hand":
            close = pad_gap <= pads_hold
            if not held and close and np.linalg.norm(right.pos - (fa[0] + [D.PINCH, 0, 0])) < 0.01:
                held = True
            if held and pad_gap > 0.02:
                held = False
            if held:
                Rm = right.rot
                ax = Rm @ np.array([0.0, -math.cos(D.L_PICK), math.sin(D.L_PICK)])
                yv = -Rm[:, 0]                      # the forceps' +y is against the closing axis (world +y)
                zv = np.cross(ax, yv)
                C = np.column_stack([ax, yv, zv])
                width = max(0.0, pad_gap - 2 * (K.F_BOW + K.F_TH))
                ang = min(K.F_ANGLE, max(K.F_MIN, width / D.PINCH))
                t0 = right.pos - D.PINCH * ax
                rz = lambda a: np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
                fa = (t0, K._quat(C @ rz(ang / 2))); fb = (t0, K._quat(C @ rz(-ang / 2)))
                tip = t0 + K.F_LEN * ax
                squeezed = pad_gap < 0.004
                if carried is None and squeezed:
                    for n in T.CUPS:
                        c = cups[n][0]
                        if abs(np.hypot(tip[0] - c[0], tip[1] - c[1]) - 0.024) < 0.006 and 0.02 < tip[2] - c[2] < 0.05:
                            carried, rel = n, c - tip
                if carried and not squeezed:
                    c = cups[carried][0].copy()
                    c[2] = T.TOP + float(T.surface_height(c)[0]) + 0.0003
                    cups[carried] = (c, (0, 0, 0, 1.0)); carried = None
                if carried:
                    cups[carried] = (tip + rel, (0, 0, 0, 1.0))
        pts = np.vstack([np.vstack(list(A.arm_points(h.name, h.q, grip=max(0.02, h.grip), skip=("link1",)).values())) for h in (left, right)])
        rp = np.vstack(list(A.arm_points("right", right.q, grip=max(0.02, right.grip), skip=("link1",)).values()))
        for area in ("field", "pack"):
            rect = T.AREAS[area][0]
            inband = (rp[:, 1] >= rect[2]) & (rp[:, 1] <= rect[3])
            if inband.any():
                front_margin = min(front_margin, float(rect[0] - rp[inband, 0].max()))
        before = dict(s["dirty"])
        T.advance(s, pts, (fa, fb), cups, {"forceps": 0.0, **{n: 0.0 for n in T.CUPS}})
        for k, v in s["dirty"].items():
            if v and not before[k]:
                log.append((steps, k, s["why"][k]))
    for _ in range(3):
        T.advance(s, pts, (fa, fb), cups, {"forceps": 0.0, **{n: 0.0 for n in T.CUPS}})
    print("mode", mode, "lot", T.LOT, "steps", steps, "score", T.score_from(not s["dirty"]["field"], s["cups_on"], s["down"], s["ready"]))
    print("dirty", s["dirty"], "cups_on", s["cups_on"], "down", s["down"], "ready", s["ready"])
    print("log", log)
    print("worst ik mm/deg", round(right.worst_mm, 2), round(right.worst_deg, 2), "least margin in front of a sterile area (cm)", round(100 * front_margin, 1))
    print("cups", {n: np.round(v[0] - [0, 0, T.TOP], 3) for n, v in cups.items()}, "tail", np.round(fa[0] - [0, 0, T.TOP], 3))

if __name__ == "__main__":
    main()
