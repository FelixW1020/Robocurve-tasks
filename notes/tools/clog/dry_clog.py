"""Play the clog demo's script without the simulator: arm reach, joint room, and rough clearances of the two hands."""
import math, sys
import numpy as np
sys.path.insert(0, ".")
from yam_arena import ik, station, task_file
import demo as D
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import armgeo as A

def boxes(hand):
    gap_ = hand.grip * D.FULL_OPEN
    out = [((-0.051, -0.033, -0.144), (0.051, 0.033, -0.071))]
    for s in (-1.0, 1.0):
        x0, x1 = sorted((s * gap_ / 2, s * (gap_ / 2 + 0.022)))
        out.append(((x0, -0.020, -0.071), (x1, 0.020, 0.013)))
    return out

def samples(hand):
    pts = []
    for lo, hi in boxes(hand):
        g = np.stack(np.meshgrid(*[np.linspace(a, b, 4) for a, b in zip(lo, hi)], indexing="ij"), -1).reshape(-1, 3)
        pts.append(g @ hand.rot.T + hand.pos)
    return np.vstack(pts)

def seg_dist(p, a, b):
    ab = b - a
    t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "full"
    T = task_file.load("task.py").module
    K = T.K
    left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    knee = T.knee_world()
    hip = knee + (K.THIGH, 0, 0)
    seat_lo = np.array([T.SEAT_FRONT, T.CHAIR_Y - T.SEAT[1] / 2, T.TOP + T.SEAT_TOP - T.SEAT[2]])
    seat_hi = np.array([T.SEAT_FRONT + T.SEAT[0], T.CHAIR_Y + T.SEAT[1] / 2, T.TOP + T.SEAT_TOP])
    lknee = knee + (0, -K.LEG_GAP, 0)
    worst = {"hands": (9, 0), "thigh": (9, 0), "seat": (9, 0), "left_leg": (9, 0), "table": (9, 0)}
    room = {"left": 9.0, "right": 9.0}
    step, marks = 0, {}
    arms = (9.0, 0, None, None)
    log = []
    for _ in D.script(T, left, right, mode, idle_s=5):
        step += 1
        D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
        for h in (left, right):
            room[h.name] = min(room[h.name], float(np.minimum(h.q - ik.LOWER, ik.UPPER - h.q).min()))
        a, b = samples(left), samples(right)
        d = np.linalg.norm(a[:, None] - b[None], axis=2).min()
        both = np.vstack([a, b])
        checks = {"hands": d,
                  "thigh": seg_dist(b, knee, hip).min() - 0.038,                       # the clog hand against the right thigh and knee
                  "seat": np.linalg.norm(np.maximum(0, np.maximum(seat_lo - both, both - seat_hi)), axis=1).min(),
                  "left_leg": seg_dist(both, lknee, lknee + (0, 0, -K.SHANK - 0.02)).min() - 0.033,
                  "table": both[:, 2].min() - T.TOP}
        for k, v in checks.items():
            if v < worst[k][0]:
                worst[k] = (float(v), step)
        if step % 4 == 0:
            pl, pr = A.arm_points("left", left.q, left.grip), A.arm_points("right", right.q, right.grip)
            dd, na, nb = A.closest(pl, pr)
            log.append((step, dd, na, nb))
            if dd < arms[0]:
                arms = (dd, step, na, nb)
        if step % 40 == 0:
            deg = D.knee_now(T) if mode != "front" and step > 120 else 0.0
            print(f"step {step:4d} knee {deg:5.1f}  L tool {np.round(left.pos - [0,0,T.TOP], 3)} grip {left.grip:.2f}  R tool {np.round(right.pos - [0,0,T.TOP], 3)} grip {right.grip:.2f}  hands apart {d*1000:5.0f} mm")
    print("steps", step, "worst IK mm", round(left.worst_mm, 2), round(right.worst_mm, 2), "deg", round(left.worst_deg, 2), round(right.worst_deg, 2))
    print("least joint room (rad)", {k: round(v, 3) for k, v in room.items()})
    print("arms closest:", round(arms[0] * 1000, 1), "mm at step", arms[1], "left", arms[2], "right", arms[3])
    print("arms apart by step:", " ".join(f"{s}:{d*1000:.0f}" for s, d, _, _ in log[::5]))
    print("least clearances (mm, step):", {k: (round(v[0] * 1000, 1), v[1]) for k, v in worst.items()})
