"""Play the honing demo's arm plan offline with idealised objects and feed the task's own record.

    PYTHONPATH=<yam_arena copy> uv run --python 3.12 --with numpy python dry_hone.py <task dir> [mode] [lot]

The knife follows the right hand rigidly once its pads have closed on the handle; the steel follows the left hand.
Reports the score, the strokes, the worst IK error, the least joint room, and the least distances: between the arms,
arm to board or table, right arm to the steel, left arm to the knife, and the carried tools to the board.
"""
import math, os, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")


def main():
    task_dir = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "full"
    if len(sys.argv) > 3:
        os.environ["HONE_LOT"] = sys.argv[3]
    sys.path.insert(0, task_dir)
    import armgeo as A
    from yam_arena import ik, station, task_file
    T = task_file.load(os.path.join(task_dir, "task.py")).module
    K = T.K
    import demo as D
    left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    D.TOOL["left_rot"], D.TOOL["right_rot"] = left.rot.copy(), right.rot.copy()
    gen = D.script(T, left, right, mode, idle_s=5.0)
    s = T.new_state()
    kp, kq = T.knife_start(); sp, sq = T.steel_start()
    Kn, St = D.pose(kp, K._rotation(kq)), D.pose(sp, K._rotation(sq))
    Kn0, St0 = Kn.copy(), St.copy()
    k_rel = s_rel = None
    steps = 0
    least = {"arms": (9.0, 0), "table": (9.0, 0), "right_steel": (9.0, 0), "left_knife": (9.0, 0), "knife_board": (9.0, 0),
             "steel_board": (9.0, 0), "room": (9.0, 0), "knife_steel_idle": (9.0, 0)}
    def low(key, v):
        if v < least[key][0]:
            least[key] = (v, steps)
    r = T.BOARD_RECT
    rest = {T.KNIFE: (0.0, 0.0), T.STEEL: (0.0, 0.0)}
    while True:
        try:
            next(gen)
        except StopIteration:
            break
        steps += 1
        D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
        D.TOOL["left_rot"], D.TOOL["right_rot"] = np.array(left.rot), np.array(right.rot)
        lt, rt = D.pose(left.pos, left.rot), D.pose(right.pos, right.rot)
        lgap, rgap = left.grip * D.FULL_OPEN, right.grip * D.FULL_OPEN
        handle = (Kn @ np.r_[-D.GRIP_BACK, K.BH - K.HANDLE_H / 2 - 0.001, 0.0, 1.0])[:3]
        if k_rel is None and rgap <= 0.021 and np.linalg.norm(right.pos - handle) < 0.015:
            k_rel = D.plan(T)["knife_held"]
        if k_rel is not None and rgap > 0.025:
            k_rel = None
        if k_rel is not None:
            Kn = rt @ k_rel
        hold = (St @ np.r_[T.HOLD_AT, 0.0, 0.0, 1.0])[:3]
        if s_rel is None and lgap <= 0.027 and np.linalg.norm(left.pos - hold) < 0.015:
            s_rel = np.linalg.inv(lt) @ St
        if s_rel is not None and lgap > 0.031:
            s_rel = None
        if s_rel is not None:
            St = lt @ s_rel
        la = A.arm_points("left", left.q, grip=max(0.02, left.grip), skip=("link1",))
        ra = A.arm_points("right", right.q, grip=max(0.02, right.grip), skip=("link1",))
        low("arms", A.closest(la, ra)[0])
        lp, rp = np.vstack(list(la.values())), np.vstack(list(ra.values()))
        pts = np.vstack([lp, rp])
        over = (pts[:, 0] >= r[0]) & (pts[:, 0] <= r[1]) & (pts[:, 1] >= r[2]) & (pts[:, 1] <= r[3])
        low("table", min(float((pts[over, 2] - T.TOP - T.BOARD_TOP).min()) if over.any() else 9.0, float((pts[~over, 2] - T.TOP).min())))
        kpose = (Kn[:3, 3], K._quat(Kn[:3, :3])); spose = (St[:3, 3], K._quat(St[:3, :3]))
        spts = K.steel_points(*spose); kpts = K.knife_points(*kpose)
        rod = np.array([St[:3, 3] + St[:3, 0] * x for x in np.linspace(0, K.ROD_L + K.GUARD_T + K.S_HANDLE, 80)])
        low("right_steel", T._apart(rp, rod) - 0.015)
        low("left_knife", T._apart(lp, kpts))
        if k_rel is not None:
            bl = K.blade_points(*kpose)
            ob = (bl[:, 0] >= r[0]) & (bl[:, 0] <= r[1]) & (bl[:, 1] >= r[2]) & (bl[:, 1] <= r[3])
            if ob.any():
                low("knife_board", float((bl[ob, 2] - T.TOP - T.BOARD_TOP).min()))
        if s_rel is not None:
            ob = (rod[:, 0] >= r[0]) & (rod[:, 0] <= r[1]) & (rod[:, 1] >= r[2]) & (rod[:, 1] <= r[3])
            if ob.any():
                low("steel_board", float((rod[ob, 2] - T.TOP - T.BOARD_TOP).min()) - K.ROD_R)
        for h in (left, right):
            low("room", float(np.minimum(h.q - ik.LOWER, ik.UPPER - h.q).min()))
        c = T.touch(kpose, spose)
        if s["now"] is None and c["gap"] > T.TOUCH:
            low("knife_steel_idle", T._apart(K.blade_points(*kpose), rod) - K.ROD_R)
        hands = [(left.pos, np.vstack([la[n] for n in ("link5", "gripper", "tip_left", "tip_right")])),
                 (right.pos, np.vstack([ra[n] for n in ("link5", "gripper", "tip_left", "tip_right")]))]
        T.advance(s, kpose, spose, 0.0, hands, rest, 1.0 if c["gap"] <= 0.001 else 0.0)   # idealised: touching means loaded
        if steps % 200 == 0:
            print(f"  step {steps}: L {np.round(left.pos - [0, 0, T.TOP], 3)} R {np.round(right.pos - [0, 0, T.TOP], 3)} counted {s['counted']}")
    T._close(s)
    print("mode", mode, "lot", T.LOT, "steps", steps, "score",
          T.score_from(bool(s["void"]), s["counted"], s["knife_down"], s["steel_down"], s["edge_away"], s["let_go"], s["still"]))
    print("void", s["void"], "| counted", s["counted"], "| down", s["knife_down"], s["steel_down"], "edge_away", s["edge_away"], "let_go", s["let_go"],
          "nearest hand mm", s["nearest_hand_mm"])
    for k in s["strokes"]:
        print("   stroke", k)
    print("worst ik mm/deg: left", round(left.worst_mm, 2), round(left.worst_deg, 2), "right", round(right.worst_mm, 2), round(right.worst_deg, 2))
    print("least (cm, step):", {k: (round(100 * v[0], 1), v[1]) for k, v in least.items() if k != "room"}, "| joint room rad", round(least["room"][0], 3), least["room"][1])
    print("knife moved back to start within mm:", round(1000 * float(np.abs(Kn - Kn0).max()), 1), "steel:", round(1000 * float(np.abs(St - St0).max()), 1))


if __name__ == "__main__":
    main()
