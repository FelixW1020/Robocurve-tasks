"""Gate 2, final plan: the left hand holds the elbow's level leg (pointing away from the robot) from the left, a finger above
and one below; the right hand seats one half of the clamp from the right, sweeps the other half round the back, pushes it home
from the left front, swings the bolt in and turns the wing nut."""
import sys, math
import numpy as np
from g4 import F, A, D, UP, sols, pipe_gap
X, Y, Z = np.eye(3)
HAND = ("link4", "link5", "gripper", "tip_left", "tip_right")
def hand_low(arm, q, grip):
    pts = A.arm_points(arm, q, grip)
    return min(float(pts[n][:, 2].min()) for n in HAND) - F.TOP

def run(cx, cy, zc, es=(0.33, -0.10, 0.085), cs=(0.19, -0.067, 0.085), gp=(0.20, -0.20, 0.032)):
    c = np.array([cx, cy, zc]); la = zc - 0.0709
    hold = ("L hold", "left", np.array([cx + 0.052, cy, la]), F.frame(-Y, UP), 0.42)
    work = [
        ("R seat half", c + np.array([0, -0.036, 0]), F.frame(Y, UP), 0.25),
        ("R back off", c + np.array([0, -0.120, 0]), F.frame(Y, UP), 0.4),
        ("R sweep from", c + np.array([0.095, 0.030, 0]), F.frame(Y, UP), 0.0),
        ("R sweep to", c + np.array([0.052, 0.030, 0]), F.frame(Y, UP), 0.0),
        ("R push from", c + np.array([0.0, 0.085, 0]), F.frame(X, UP), 0.0),
        ("R push to", c + np.array([0.0, 0.046, 0]), F.frame(X, UP), 0.0),
        ("R nut out", c + np.array([-0.087, -0.011, 0]), F.frame(Y, UP), 0.55),
        ("R nut in 0", c + np.array([-0.046, -0.037, 0]), F.frame(Y, UP), 0.55),
        ("R nut in 90", c + np.array([-0.046, -0.037, 0]), F.frame(Y, np.cross(Y, UP)), 0.55),
        ("R nut in 180", c + np.array([-0.046, -0.037, 0]), F.frame(Y, -UP), 0.55),
    ]
    other = [
        ("L take elbow", "left", np.array([es[0] + 0.052, es[1], es[2]]), F.frame(-Y, UP), 0.42),
        ("L under joint", "left", np.array([cx + 0.052, cy, la - 0.02]), F.frame(-Y, UP), 0.42),
        ("R gasket up", "right", np.array([gp[0], gp[1], gp[2] + 0.004]), F.frame(-Z, -Y), 0.6),
        ("R gasket on", "right", np.array([es[0], es[1], es[2] + 0.0709 + 0.004]), F.frame(-Z, -Y), 0.6),
        ("R take clamp", "right", np.array([cs[0], cs[1] - 0.036, cs[2] + 0.0095]), F.frame(Y, UP), 0.25),
        ("R carry", "right", np.array([cx, cy - 0.12, zc]), F.frame(Y, UP), 0.25),
    ]
    ql = sols(*hold[1:4])
    print(f"joint ({cx:.2f}, {cy:+.2f}, {zc:.3f}):  L hold: {len(ql)} solution(s)", flush=True)
    if not ql: return
    for k, p, R, g in work:
        qs = sols("right", p, R)
        if not qs:
            print(f"   {k:13s} OUT OF REACH", flush=True); continue
        best = None
        for a_ in ql:
            for b_ in qs:
                d = A.closest(A.arm_points("left", a_, 0.42), A.arm_points("right", b_, g))
                if best is None or d[0] > best[0]:
                    best = (d[0], d[1], d[2], pipe_gap("right", b_, g, c), hand_low("right", b_, g))
        print(f"   {k:13s} arms {1000 * best[0]:4.0f} mm ({best[1]}-{best[2]}); right hand to tube {1000 * best[3]:4.0f} mm; its lowest point {1000 * best[4]:4.0f} mm above the table", flush=True)
    print(f"   L hold: to tube {1000 * pipe_gap('left', ql[0], 0.42, c, z0=-0.04):.0f} mm (above the leg), lowest point {1000 * hand_low('left', ql[0], 0.42):.0f} mm above the table", flush=True)
    for k, arm, p, R, g in other:
        qs = sols(arm, p, R)
        print(f"   {k:13s} {'ok, lowest point %.0f mm above the table' % (1000 * hand_low(arm, qs[0], g)) if qs else 'OUT OF REACH'}", flush=True)

if __name__ == "__main__":
    run(0.30, 0.02, 0.170)
    run(0.30, 0.04, 0.180)
