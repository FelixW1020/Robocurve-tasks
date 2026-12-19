"""Gate: reach of the left hand along the handle's arc (level hand, turned with the handle, fingers above and below the
bar), with the lift over the hasp's lip; reach of the right hand for the keeper's flip; READY arms against the fixture."""
import math, os, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as A
from yam_arena import task_file
from yam_arena.constants import READY
TASK = "/Users/felixwang1020/wt-door22/tasks/lock-a-trailer-doors-lock-rod/task.py"
for lot in ("A", "B"):
    os.environ["DOOR_LOT"] = lot
    T = task_file.load(TASK).module; K = T.K
    d = np.array([T.ORIGIN[0], T.ORIGIN[1], 0.0])
    print(f"== layout {lot}: origin {T.ORIGIN}, start {T.THETA_START}")
    for lever in (0.17, 0.20):
        for sign in (1, -1):
            for pitch in (0, 15):
                seq = [(th, 0.0) for th in np.linspace(T.THETA_START, 8, 9)] + [(8, 4), (4, 4), (-0.5, 4), (-0.5, -0.5)]
                seed, worst, room, bad = None, 0, 9, []
                for th, li in seq:
                    p, a, up, along = K.grip_pose(d, th, li, lever)
                    ap = a * math.cos(math.radians(pitch)) - up * math.sin(math.radians(pitch)) if pitch else a
                    # a hand pitched down about the handle's line keeps its closing axis square to the bar only if pitch is 0
                    R = F.frame(ap, sign * up)
                    r = F.reach("left", p - 0.003 * a, R)
                    if not F.ok(r, 0.05): bad.append((round(float(th), 1), li, round(r[0], 1), round(r[1], 1), round(r[2], 2)))
                    room = min(room, r[2])
                print(f"  left grasp lever {lever} closing {'+up' if sign > 0 else '-up'} pitch {pitch}: least room {room:.2f} bad {bad[:4]}{'...' if len(bad) > 4 else ''}")
    kp = d + K.KEEP_AT
    for lean in (20, 30, 40):
        for cl in ((0, 1, 0), (0, -1, 0)):
            R = F.frame((math.cos(math.radians(lean)), 0, -math.sin(math.radians(lean))), cl)
            res = []
            for dy in (-0.055, -0.03, 0.0, 0.02):
                p = kp + (-0.016, dy, 0.030)
                r = F.reach("right", p, R); res.append("ok%.2f" % r[2] if F.ok(r, 0.05) else "NO(%.0f,%.0f)" % (r[0], r[1]))
            print(f"  right flick lean {lean} closing {cl}: {res}   at x {kp[0]-0.016:.3f} y {kp[1]:.3f} z {kp[2]+0.03:.3f}")
    # READY arms against the fixture and the handle at its start
    solid = [K.place(d + (0, 0, F.TOP), (0, 0, 0, 1), p[0]) for p in K.door_pieces() if p[2]]
    hp, hq = K.handle_pose(d + (0, 0, F.TOP), T.THETA_START, 0.0)
    hand = K.place(hp, hq, K.handle_pieces()[0][0])
    def dense(P, n=300, rng=np.random.default_rng(1)):
        return rng.dirichlet(np.ones(len(P)) * 0.5, n) @ P
    for arm in ("left", "right"):
        pts = np.vstack(list(A.arm_points(arm, READY, 1.0).values()))
        dm = min(float(np.sqrt(((pts[::2, None] - dense(s)[None]) ** 2).sum(-1)).min()) for s in solid)
        dh = float(np.sqrt(((pts[::2, None] - dense(hand, 600)[None]) ** 2).sum(-1)).min())
        print(f"  READY {arm}: nearest fixture {dm*100:.1f} cm, nearest handle {dh*100:.1f} cm; arm x range {pts[:,0].min():.2f}..{pts[:,0].max():.2f}, z max {pts[:,2].max()-F.TOP:.2f}")
    tip = K.grip_pose(d, T.THETA_START, 0, K.TIP_R)[0]
    print("  handle tip at start", np.round(tip, 3), " grip point lever 0.17:", np.round(K.grip_pose(d, T.THETA_START, 0, 0.17)[0], 3))
