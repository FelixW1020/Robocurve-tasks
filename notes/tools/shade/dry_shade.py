"""Dry run of the lampshade demo on the Mac: the whole two-arm plan with ideal tracking. IK errors, joint room, and
the clearances between the two arms, each arm and the lamp, and each arm and the shade (which follows the right hand
once it has been taken)."""
import math, os, sys
import numpy as np
TASK = "/Users/felixwang1020/wt-shade/tasks/fit-a-lampshade-on-a-table-lamp"
sys.path.insert(0, TASK)
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import armgeo as A
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/shade")
import dense as DN
from yam_arena import ik, station, task_file

def main(lot, mode):
    os.environ["SHADE_LOT"] = lot
    for m in ("task", "demo"):
        sys.modules.pop(m, None)
    T = task_file.load(TASK + "/task.py").module
    K = T.K
    import demo as D
    p = D.plan(T)
    print(f"lot {lot} {mode}: take {np.round(p['take'] - [0,0,T.TOP], 3)} carry z {p['carry_z']-T.TOP:.3f} seat z {p['seat_z']-T.TOP:.3f} stem {np.round(p['stem'] - [0,0,T.TOP], 3)}; seat depth {1000*K.SEAT:.1f} mm top seated {K.TOP_SEATED:.4f}")
    left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    lamp_pos = T.lamp_start()[0] - [0, 0, T.TOP]
    rot_s, at_s = D.shade_hold(K)
    step, room = 0, {"left": 9.0, "right": 9.0}
    worst = {k: (9.0, 0, "") for k in ("arms", "L-lamp", "R-lamp", "L-shade", "R-shade(body)", "R-fingers-shade(open)", "table")}
    grip_seen = []
    big = 0.0
    qprev = {"left": left.q.copy(), "right": right.q.copy()}
    held, log = False, []
    for _ in D.script(T, left, right, mode, idle_s=3):
        step += 1
        D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
        for h in (left, right):
            room[h.name] = min(room[h.name], float(np.minimum(h.q - ik.LOWER, ik.UPPER - h.q).min()))
            big = max(big, float(np.abs(h.q - qprev[h.name]).max())); qprev[h.name] = h.q.copy()
        if not held and held is not None and step > 60 and abs(right.grip - D.gap(D.SPAN_GRIP)) < 1e-6:
            held = True
        if held and right.grip > D.gap(D.SPAN_GRIP) + 0.01:
            held = None                                   # let go: the shade stays where it was
        if step % 3:
            continue
        pl, pr = A.arm_points("left", left.q, left.grip), A.arm_points("right", right.q, right.grip)
        tab = lambda d: {n: v - [0, 0, T.TOP] for n, v in d.items()}   # noqa: E731
        tl, tr = tab(pl), tab(pr)
        if held:                                          # the shade's pose from the right hand's
            Rs = right.rot @ rot_s.T
            shade_pos, shade_q = (right.pos - [0, 0, T.TOP]) - Rs @ at_s, K._quat(Rs)
        elif held is False:
            shade_pos, shade_q = T.shade_start()[0] - [0, 0, T.TOP], T.shade_start()[1]
        dd, na, nb = A.closest(pl, pr)
        checks = {"arms": (dd, f"{na}/{nb}"),
                  "L-lamp": (K.lamp_distance(np.vstack(list(tl.values())), lamp_pos, (0, 0, 0, 1)), ""),
                  "R-lamp": (K.lamp_distance(np.vstack(list(tr.values())), lamp_pos, (0, 0, 0, 1)), ""),
                  "L-shade": (K.shade_distance(np.vstack(list(tl.values())), shade_pos, shade_q), ""),
                  "R-shade(body)": (K.shade_distance(np.vstack([tr[n] for n in ("gripper", "link5", "link4", "link3")]), shade_pos, shade_q), ""),
                  "table": (min(np.vstack(list(tl.values()))[:, 2].min(), np.vstack(list(tr.values()))[:, 2].min()), "")}
        dn = {n: v - [0, 0, T.TOP] for n, v in DN.hand_points("right", right.q, right.grip).items()}
        fingers = K.shade_distance(np.vstack([dn["tip_left"], dn["tip_right"]]), shade_pos, shade_q)
        checks["R-shade(body)"] = (K.shade_distance(dn["gripper"], shade_pos, shade_q), "")
        if right.grip >= D.gap(D.SPAN_OPEN) - 1e-6:
            checks["R-fingers-shade(open)"] = (fingers, "")
        elif held:
            grip_seen.append(fingers)
        for k, (v, why) in checks.items():
            if v < worst[k][0]:
                worst[k] = (float(v), step, why)
        if step % 30 == 0:
            log.append(f"  step {step:4d} L {np.round(left.pos - [0,0,T.TOP], 3)} g {left.grip:.2f} R {np.round(right.pos - [0,0,T.TOP], 3)} g {right.grip:.2f} arms {1000*dd:.0f} mm")
    print("\n".join(log[::2]))
    print(f"  steps {step} ({step/20:.1f} s); worst IK mm L {left.worst_mm:.2f} R {right.worst_mm:.2f} deg L {left.worst_deg:.2f} R {right.worst_deg:.2f}; biggest joint step {math.degrees(big):.1f} deg")
    print("  least joint room (rad)", {k: round(v, 3) for k, v in room.items()})
    print("  least clearances (mm, step):", {k: (round(v[0] * 1000, 1), v[1], v[2]) for k, v in worst.items()})
    if grip_seen:
        print(f"  fingers into the shade's panels while holding (ideal tracking; the squeeze): {-1000*min(grip_seen):.1f} mm")

if __name__ == "__main__":
    lots = [a for a in sys.argv[1:] if a in ("A", "B")] or ["A", "B"]
    modes = [a for a in sys.argv[1:] if a not in ("A", "B")] or ["full"]
    for lot in lots:
        for mode in modes:
            main(lot, mode)
