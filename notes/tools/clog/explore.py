"""Try hand poses for the clog task: how far apart are the two arms at the key moments?"""
import itertools, math, sys
import numpy as np
sys.path.insert(0, ".")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import armgeo as A
F = A.F
from yam_arena import task_file
import demo as D

T = task_file.load("task.py").module
K = T.K
TOPV = np.array([0, 0, T.TOP])

def solve(arm, p, R):
    r = F.reach(arm, np.asarray(p) - TOPV, R)
    return (r[3] if F.ok(r, room=0.05) else None), r

def case(lean_l, lean_r, down, clog_at, yaw_l=0.0, verbose=False):
    al, ar = math.radians(lean_l), math.radians(lean_r)
    # the leg hand may also come in turned about the vertical (yaw_l): from the side (0) toward from behind-the-side
    cy, sy = math.cos(math.radians(yaw_l)), math.sin(math.radians(yaw_l))
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    L0 = Rz @ F.frame((0, -math.sin(al), -math.cos(al)), (-1, 0, 0))
    R0 = F.frame((math.sin(ar), 0, -math.cos(ar)), (0, -1, 0))
    worst = []
    for name, deg, origin in (("under", 30.0, None), ("in", 30.0, D.clog_origin(T, 30.0)), ("mid", 15.0, D.clog_origin(T, 15.0)), ("on", 0.0, D.clog_origin(T, 0.0, lift=0.001))):
        r = D.rot_y(-math.radians(deg))
        pl = T.knee_world() + r @ np.array([0, 0, -down])
        if origin is None:
            u = D.clog_origin(T, deg, toes=D.OPEN_AT)
            origin = np.array([u[0], u[1], T.TOP + K.SOLE_T + 0.005])
        pr = origin + np.asarray(clog_at)
        ql, rl = solve("left", pl, r @ L0)
        qr, rr = solve("right", pr, R0)
        if ql is None or qr is None:
            worst.append((name, None, f"IK L{'ok' if ql is not None else 'x'} R{'ok' if qr is not None else 'x'}"))
            continue
        d, na, nb = A.closest(A.arm_points("left", ql, 0.55), A.arm_points("right", qr, 0.7))
        worst.append((name, round(d * 1000), f"{na}/{nb}"))
    return worst

def palm_gap(lean_r, clog_at):
    """Least height of the hand's centre-spanning parts (carriage, housing) above the clog's top, over the clog (m)."""
    a = math.radians(lean_r)
    ap = np.array([math.sin(a), 0.0, -math.cos(a)])          # approach, in the clog's x-z plane
    ty = np.array([-math.cos(a), 0.0, -math.sin(a)])         # tool y (the side of the hand that faces down)
    best = 9.0
    for L in np.arange(0.060, 0.150, 0.004):
        hw = 0.034 if L < 0.071 else 0.033
        for t in np.linspace(-hw, hw, 9):
            p = np.asarray(clog_at, float) - L * ap + t * ty
            x, z = p[0], p[2]
            if -K.WALL <= x <= K.VAMP:
                top = (K.roof(max(x, 0.0)) + K.WALL) * (0.8 if x < 0 else 1.0)
                best = min(best, z - top)
            elif K.VAMP < x <= K.LIN + K.WALL:
                best = min(best, z - 0.030)
    return best

if __name__ == "__main__":
    for x_at, z_at in ((0.030, 0.012), (0.045, 0.012), (0.062, 0.012)):
        for lean_r in (30, 40, 45, 50, 60):
            g = palm_gap(lean_r, (x_at, 0, z_at))
            for down in (0.06, 0.10):
                print(f"clog_at x {x_at} leanR {lean_r} grip {down}: palm over clog {g*1000:6.1f} mm ;", case(65, lean_r, down, (x_at, 0, z_at)))
