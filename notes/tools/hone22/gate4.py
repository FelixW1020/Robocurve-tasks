"""Full stroke scan with arm-arm clearance: steel spot S, knife direction phi, left approach angle."""
import math, sys, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as A
from gate2 import rot

BASE_Z, ROD = 0.030, 0.259
GRIP_UP = 0.045            # left tool point above the guard's top
HANDLE_C = 0.038           # knife handle centre above the edge line
GRIP_BACK = 0.065          # right tool point behind the heel
TILT = math.radians(17)

def knife_hand(S, phi, face, s_contact, zc, tip_rise=0.0):
    """Right tool pose for contact s_contact m in front of the heel at height zc on the steel's flank. face=+1: knife on the steel's left."""
    f = math.radians(phi)
    d = np.array([math.cos(f), math.sin(f), 0.0]); side = np.array([-math.sin(f), math.cos(f), 0.0])
    th = math.pi / 2 - face * TILT            # roll from flat (edge toward -side when flat)
    R = rot(d, th) @ F.frame(d, np.cross(d, side))
    e = rot(d, th) @ (-side)                   # spine->edge direction
    n = np.cross(d, e)
    # contact point on the edge: at the steel's flank
    c = np.array([S[0], S[1], zc]) + face * 0.0055 * side
    heel = c - s_contact * d - tip_rise * (-e)
    p = heel - GRIP_BACK * d - HANDLE_C * e
    return p, R, d, e

def main():
    for S, phi, la in itertools.product(((0.36, 0.15), (0.42, 0.15), (0.42, 0.10), (0.46, 0.08), (0.48, 0.05), (0.40, 0.20)), (20, 30, 45), (15, 30, 45)):
        a = math.radians(la)
        ap = np.array([math.sin(a), -math.cos(a), 0.0]); cl = -np.array([math.cos(a), math.sin(a), 0.0])
        Rl = F.frame(ap, cl)
        zl = BASE_Z + ROD + 0.012 + GRIP_UP
        rl = F.reach("left", (S[0], S[1], zl), Rl)
        if not F.ok(rl, 0.05):
            print(f"S {S} phi {phi} left {la}: left hold fails"); continue
        la_pts = A.arm_points("left", rl[3], grip=0.35)
        worst, okall, rooms = 9.0, True, []
        for face in (+1, -1):
            for s, zc, rise in ((0.02, BASE_Z + 0.235, 0.0), (0.10, BASE_Z + 0.165, 0.002), (0.19, BASE_Z + 0.085, 0.028)):
                p, R, d, e = knife_hand(S, phi, face, s, zc, rise)
                rr = F.reach("right", p, R)
                if not F.ok(rr, 0.05):
                    okall = False; rooms.append(-1); continue
                rooms.append(round(rr[2], 2))
                ra = A.arm_points("right", rr[3], grip=0.25)
                worst = min(worst, A.closest(la_pts, ra)[0])
                # right arm vs the steel (rod + handle): a line of points
                st = np.array([[S[0], S[1], z] for z in np.linspace(BASE_Z, BASE_Z + ROD + 0.15, 60)])
                rp = np.vstack(list(ra.values()))
                dd = np.linalg.norm(rp[:, None, :] - st[None, :, :], axis=2).min()
                worst = min(worst, dd - 0.016)
        print(f"S {S} phi {phi} left {la}: left room {rl[2]:.2f} right rooms {rooms} {'ALL' if okall else 'no'} least clearance {100*worst:.1f} cm")

if __name__ == "__main__":
    main()
