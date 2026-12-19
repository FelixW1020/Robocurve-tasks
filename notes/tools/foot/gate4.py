"""(a) lift needed for the plate's sweep vs plate width and knee spacing; (b) opposite arm's reach to the upright plate's
front edge (open gripper astride it); (c) same-side hold at constant pitch: clearance of the real arm shapes from the foot."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as A
import gate1 as G
from gate1 import frame, ZK
from gate2 import best, seeds
from yam_arena import ik

print("(a) plate-sweep clearance (mm) by lift angle")
for PW, yk, yh in ((0.178, 0.11, 0.205), (0.152, 0.11, 0.205), (0.152, 0.10, 0.205), (0.178, 0.09, 0.205)):
    G.PW = PW
    xk = 0.44
    row = [f"{deg}:{1000 * G.sweep_clear(math.radians(deg), xk, yk, yh, xk - 0.207, xk - 0.055):.0f}" for deg in (30, 35, 40, 45, 50, 55)]
    print(f"  plate {PW} knee y {yk} hinge {yh}: " + "  ".join(row))

print("(b) opposite (right) arm astride the +y plate's front edge, alpha 75/60, closing -y")
for xk in (0.40, 0.44, 0.48):
    for z in (0.26, 0.30):
        for alpha in (75, 60, 90):
            a = math.radians(alpha)
            R = frame((math.sin(a), 0, -math.cos(a)), (0, -1, 0))
            for y in (0.205, 0.15):
                p = np.array([xk - 0.207 + 0.02, y, z])
                q, pe, re = best("right", p, R, seeds)
                room = float(np.minimum(q - ik.LOWER, ik.UPPER - q).min())
                print(f"  xk {xk} z {z} alpha {alpha} y {y}: {pe:.0f} mm {re:.0f} deg room {room:.2f}")

print("(c) same-side (left) arm holds the +y shank at constant pitch; min distance of arm shapes to the foot and to the leg below the grip")
yk = 0.11
for xk in (0.44,):
    for RG in (0.24, 0.27):
        for a0 in (75, 60, 50, 40):
            q = None; row = []
            for deg in (0, 20, 35, 50):
                th = math.radians(deg)
                p = np.array([xk - RG * math.sin(th), yk, ZK - RG * math.cos(th)])
                a = math.radians(a0)
                R = frame((math.sin(a), 0, -math.cos(a)), (0, -1, 0))
                q, pe, re = best("left", p, R, ([q] if q is not None else []) + seeds)
                room = float(np.minimum(q - ik.LOWER, ik.UPPER - q).min())
                P = G.leg_pts(th, xk, yk)
                # leg points more than 4 cm (along the leg) below the grip, and the foot
                loc = (P - [xk, yk, ZK])
                along = -(loc[:, 0] * math.sin(th) * -1 + loc[:, 2] * math.cos(th))  # distance below the knee along the leg
                along = -( -loc[:, 0] * math.sin(th) + loc[:, 2] * math.cos(th))
                far = P[along > RG + 0.045] + [0, 0, F.TOP]
                arm = A.arm_points("left", q, 0.7)
                d = min(float(np.sqrt(((pts[:, None] - far[None]) ** 2).sum(-1)).min()) for pts in arm.values())
                row.append(f"{deg}:{'ok' if pe < 3 and re < 2 else 'IK!'} r{room:.2f} d{1000 * d:.0f}")
            print(f"  xk {xk} RG {RG} a0 {a0}: " + "  ".join(row))
