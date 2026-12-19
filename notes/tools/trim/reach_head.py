"""Gate check for the trimmer-head idea: can one hand hold a 110 mm head by pinching its rim through the thickness
(the only way a 93.9 mm gripper can hold it) while the other pushes a line held level into an eyelet on the far side?
Head diameter and thickness are ESTIMATES (no maker publishes them)."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import armgeo as A
F = A.F

def frame_xz(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    z = z / np.linalg.norm(z); x = x - z * (x @ z); x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])

def solve(arm, p, R, room=0.05):
    r = F.reach(arm, np.asarray(p, float), R)
    return (r[3] if F.ok(r, room=room) else None), r

RAD, GRIPIN, HOLD_BACK, INS = 0.055, 0.012, 0.06, 0.05
for tilt in (0, 35):
    t = math.radians(tilt)
    n = np.array([-math.sin(t), 0.0, math.cos(t)])          # head axis: face tilted toward the robot (-x) by tilt
    u = np.array([math.cos(t), 0.0, math.sin(t)])           # in-plane direction pointing away from the robot
    v = np.array([0.0, 1.0, 0.0])                           # in-plane, horizontal: the eyelet diameter
    for z0 in (0.10,):
        for x0 in (0.28, 0.34):
            C = np.array([x0, 0.0, z0])
            print(f"== tilt {tilt} deg, head centre {C}")
            for ins_arm, hold_arm, s in (("right", "left", -1.0), ("left", "right", 1.0)):
                # the line: level, along y, pushed toward the centre from the inserting arm's side
                p0 = C + s * (RAD + HOLD_BACK) * v
                p1 = C + s * (RAD + HOLD_BACK - INS) * v
                best = None
                for nm, R in (("down hand", frame_xz((1, 0, 0), (0, 0, -1))), ("down hand, rolled", frame_xz((-1, 0, 0), (0, 0, -1))),
                              ("hand leaning 40 back", frame_xz((1, 0, 0), (-math.sin(0.7), 0, -math.cos(0.7)))),
                              ("hand leaning 40 back, rolled", frame_xz((-1, 0, 0), (-math.sin(0.7), 0, -math.cos(0.7))))):
                    q0, r0 = solve(ins_arm, p0, R); q1, r1 = solve(ins_arm, p1, R)
                    if q0 is not None and q1 is not None:
                        best = (nm, q0, q1); break
                if best is None:
                    print(f"   {ins_arm} inserts: NO pose"); continue
                # holds: pinch through the thickness (closing along the head axis) at four places on the rim
                out = []
                for hn, d in (("near rim", -u), ("own side", -s * v), ("near-own 45", (-u - s * v) / math.sqrt(2)), ("near-own 20", -u * math.sin(0.35) - s * v * math.cos(0.35)), ("near-own 70", -u * math.sin(1.22) - s * v * math.cos(1.22))):
                    tp = C + (RAD - GRIPIN) * d
                    for an, ap in (("radial", -d), ("30 down", -d * math.cos(0.52) - n * math.sin(0.52)), ("50 down", -d * math.cos(0.87) - n * math.sin(0.87))):
                        Rh = frame_xz(n, ap)
                        qh, rh = solve(hold_arm, tp, Rh)
                        if qh is None:
                            continue
                        dd = min(A.closest(A.arm_points(hold_arm, qh, 0.45), A.arm_points(ins_arm, q, 0.05))[0] for q in best[1:])
                        out.append(f"{hn}/{an}: ok room {rh[2]:.2f}, arms {dd*1000:.0f} mm")
                print(f"   {ins_arm} inserts ({best[0]}); {hold_arm} holds -> " + "; ".join(out))
