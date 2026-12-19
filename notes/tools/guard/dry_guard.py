"""Play the knife edge-guard demo's arm plan offline with idealised objects and feed the task's own record.

    PYTHONPATH=<yam_arena copy> uv run --offline --python 3.12 --with numpy python dry_guard.py <task dir> [mode] [lot]

The knife follows the left hand rigidly once its pads have closed on the handle; the guard follows the right hand
while its pads are closed on it, and the knife once the right hand has let go with some of the edge in its slot.
Reports the score, the record, the worst IK error, the least joint room, the least distance between the two arms,
between an arm and the board or the table, and between an arm and the bare edge. It cannot check contacts, grips or
slipping.
"""
import math, os, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")


def main():
    task_dir = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "full"
    if len(sys.argv) > 3:
        os.environ["GUARD_LOT"] = sys.argv[3]
    sys.path.insert(0, task_dir)
    import fastik as F
    import armgeo as A
    from yam_arena import ik, station, task_file
    T = task_file.load(os.path.join(task_dir, "task.py")).module
    K = T.K
    import demo as D
    left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    gen = D.script(T, left, right, mode, idle_s=5.0)
    s = T.new_state()
    kp, kq = T.knife_start(); gp, gq = T.guard_start()
    Kn, G = D.pose(kp, K._rotation(kq)), D.pose(gp, K._rotation(gq))
    k_rel = g_rel = g_on = None
    steps, arms_min, board_min, room_min, log = 0, (9.0, None, None, 0), 9.0, 9.0, []
    rest = {T.KNIFE: (0.0, 0.0), T.GUARD: (0.0, 0.0)}
    r = T.BOARD_RECT
    while True:
        try:
            next(gen)
        except StopIteration:
            break
        steps += 1
        D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
        lt, rt = D.pose(left.pos, left.rot), D.pose(right.pos, right.rot)
        lgap, rgap = left.grip * D.FULL_OPEN, right.grip * D.FULL_OPEN
        handle = (Kn @ np.r_[-D.Y_GRIP, K.BH - K.HANDLE_H / 2, 0.0, 1.0])[:3]
        blade = (Kn @ np.r_[0.060, K.BH / 2, 0.0, 1.0])[:3]
        if k_rel is None and ((lgap <= 0.031 and np.linalg.norm(left.pos - handle) < 0.02) or
                              (mode == "blade" and lgap <= 0.054 and np.linalg.norm(left.pos - blade) < 0.02)):
            k_rel = np.linalg.inv(lt) @ Kn
        if k_rel is not None and lgap > (0.06 if mode == "blade" else 0.035):
            k_rel = None
            Kn[2, 3] = T.TOP + T.BOARD_TOP + K.HANDLE_T / 2          # it settles on the board
        if k_rel is not None:
            Kn = lt @ k_rel
        fold = (G @ np.r_[D.S_GRIP, D.U_TCP, 0.0, 1.0])[:3]
        if g_rel is None and g_on is None and rgap <= 0.0065 and np.linalg.norm(right.pos - fold) < 0.01:
            g_rel = np.linalg.inv(rt) @ G
        if g_rel is not None and rgap > 0.008:
            g_rel = None
            inside, _ = K.in_slot(K.edge_points(Kn[:3, 3], K._quat(Kn[:3, :3])), G[:3, 3], K._quat(G[:3, :3]))
            if inside.any():
                g_on = np.linalg.inv(Kn) @ G
        if g_rel is not None:
            G = rt @ g_rel
        elif g_on is not None:
            G = Kn @ g_on
        la = A.arm_points("left", left.q, grip=max(0.02, left.grip), skip=("link1",))
        ra = A.arm_points("right", right.q, grip=max(0.02, right.grip), skip=("link1",))
        d = A.closest(la, ra)
        if d[0] < arms_min[0]:
            arms_min = (d[0], d[1], d[2], steps)
        pts = np.vstack(list(la.values()) + list(ra.values()))
        over = (pts[:, 0] >= r[0]) & (pts[:, 0] <= r[1]) & (pts[:, 1] >= r[2]) & (pts[:, 1] <= r[3])
        board_min = min(board_min, float((pts[over, 2] - T.TOP - T.BOARD_TOP).min()) if over.any() else 9.0,
                        float((pts[~over, 2] - T.TOP).min()))
        for h in (left, right):
            room_min = min(room_min, float(np.minimum(h.q - ik.LOWER, ik.UPPER - h.q).min()))
        was = s["touched"]
        T.advance(s, pts, (Kn[:3, 3], K._quat(Kn[:3, :3])), (G[:3, 3], K._quat(G[:3, :3])), rest)
        if s["touched"] and not was:
            log.append(s["why"])
        if steps % 100 == 0:
            print(f"  step {steps}: L {np.round(left.pos - [0, 0, T.TOP], 3)} R {np.round(right.pos - [0, 0, T.TOP], 3)} "
                  f"covered {s['covered']} nearest {s['nearest_mm']}")
    print("mode", mode, "lot", T.LOT, "steps", steps, "score",
          T.score_from(s["touched"], s["covered"], s["all"], s["seated"], s["lying"], s["let_go"], s["still"]))
    print("record", {k: v for k, v in s.items() if k != "steps"})
    print("log", log)
    print("worst ik mm/deg: left", round(left.worst_mm, 2), round(left.worst_deg, 2), "right", round(right.worst_mm, 2), round(right.worst_deg, 2))
    print("least joint room (rad)", round(room_min, 3), "| arms closest (cm)", round(100 * arms_min[0], 1), arms_min[1:],
          "| arm above board/table at least (cm)", round(100 * board_min, 1))


if __name__ == "__main__":
    main()
