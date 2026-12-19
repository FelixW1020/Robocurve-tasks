"""Gate 2 (elbow version): fixed ferrule faces down at height zc. The left hand holds the elbow by its level leg (70 mm below
the joint, pointing left), a finger above and one below. The right hand brings the clamp on, squeezes it shut, swings the bolt
and turns the wing nut. Reports reach, the worst arm-to-arm clearance, and each hand's clearance from the pipe and the table."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/shade")
import fastik as F
import armgeo as A
import dense as D

UP = np.array([0, 0, 1.0])
def rz(deg):
    t = math.radians(deg); return np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])

def sols(arm, p, R, n=3, room=0.03):
    out = []
    for s in F.SEEDS:
        q, pe, re = F.solve(arm, p, R, s, iters=90)
        if pe < 1.0 and re < 1.0 and float(np.minimum(q - F.LOWER, F.UPPER - q).min()) >= room:
            if not any(np.abs(q - o).max() < 0.05 for o in out):
                out.append(q)
                if len(out) >= n: break
    return out

def pipe_gap(arm, q, grip, c, r=0.01905, z0=-0.058, z1=0.10):
    """Least distance from the hand (fingers, body) to the 38.1 mm tube on the joint's axis (m; negative = inside)."""
    pts = np.vstack(list(D.hand_points(arm, q, grip).values()))
    sel = (pts[:, 2] - F.TOP > c[2] + z0) & (pts[:, 2] - F.TOP < c[2] + z1)
    if not sel.any(): return 9.0
    return float((np.linalg.norm(pts[sel, :2] - c[:2], axis=1) - r).min())

def low(arm, q, grip):
    return min(float(p[:, 2].min()) for p in A.arm_points(arm, q, grip).values()) - F.TOP

def run(cx, cy, zc, turn, verbose=False):
    c = np.array([cx, cy, zc])
    h = rz(turn) @ np.array([1.0, 0, 0])            # centre -> hinge
    a = np.array([h[1], -h[0], 0.0])                # centre -> middle of the held half
    u = -a                                          # the held half's way on; the bolt lies along it, nut first
    RM, RL = 0.033, 0.046                           # tool point's radius on the held half; the lugs' radius
    ent = rz(26.0)                                  # the clamp turned 26 degrees about the hinge on its way in
    hinge = c + h * 0.033
    poses = [
        ("L hold", "left", c + np.array([0, 0.052, -0.070]), F.frame((1, 0, 0), UP), 0.42),
        ("R seat", "right", c + a * RM, F.frame(u, UP), 0.25),
        ("R entry", "right", hinge + ent @ (c + a * RM - hinge), F.frame(ent @ u, UP), 0.25),
        ("R squeeze", "right", c - h * RL, F.frame(h, np.cross(h, UP)), 0.65),
        ("R nut 0", "right", c - h * 0.045 - u * 0.028, F.frame(u, UP), 0.25),
        ("R nut 90", "right", c - h * 0.045 - u * 0.028, F.frame(u, np.cross(u, UP)), 0.25),
        ("R nut 180", "right", c - h * 0.045 - u * 0.028, F.frame(u, -UP), 0.25),
    ]
    res = {k: sols(arm, p, R) for k, arm, p, R, g in poses}
    head = f"cx={cx:.2f} cy={cy:+.2f} zc={zc:.2f} turn={turn:+.0f}: " + " ".join(f"{k[2:]}:{len(v)}" for k, v in res.items())
    if not all(res.values()):
        print(head, "-> out of reach", flush=True); return
    worst = 9.0; rows = []
    for k, arm, p, R, g in poses[1:]:
        best = None
        for ql in res["L hold"]:
            for qr in res[k]:
                d = A.closest(A.arm_points("left", ql, 0.42), A.arm_points("right", qr, g))
                if best is None or d[0] > best[0]:
                    best = (d[0], d[1], d[2], pipe_gap("right", qr, g, c), low("right", qr, g), pipe_gap("left", ql, 0.42, c), low("left", ql, 0.42))
        rows.append((k, best)); worst = min(worst, best[0])
    print(head, f"-> arms clear by {1000 * worst:.0f} mm at worst", flush=True)
    for k, b in rows:
        print(f"      {k:10s} arms {1000 * b[0]:4.0f} mm ({b[1]}-{b[2]})  R to tube {1000 * b[3]:4.0f} mm, R above table {1000 * b[4]:4.0f} mm;  L to tube {1000 * b[5]:4.0f}, L above table {1000 * b[6]:4.0f}", flush=True)

if __name__ == "__main__":
    for turn in (-26.0, 0.0, 26.0):
        for cx, cy in ((0.28, -0.04), (0.32, -0.04), (0.30, 0.0), (0.26, 0.0)):
            run(cx, cy, 0.20, turn)
