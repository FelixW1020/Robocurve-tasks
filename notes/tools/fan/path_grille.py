"""Can the left hand carry the front grille, level, from a stand to the fan? Hold poses along a straight line
(orientation turned evenly), every IK solution checked for joint room and the arm's lowest point."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/wt-fan/tasks/put-a-table-fan-back-together")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as G
import fankit as K

RAD = K.RIM_IN + K.BAND_T + 0.014

def pose(centre, world_az, z, sign):
    a = math.radians(world_az)
    out = np.array([math.cos(a), math.sin(a), 0.0])
    return np.array([centre[0] + RAD * out[0], centre[1] + RAD * out[1], z]), F.frame(-out, (0, 0, sign))

def good(arm, p, R, q_prev=None):
    best = None
    for pe, re, room, q in F.reach(arm, p, R, all_=True):
        if room < 0.04:
            continue
        pts = G.arm_points(arm, q, 0.36)
        low = min(float(v[:, 2].min()) for v in pts.values()) - F.TOP
        if low < 0.008:
            continue
        jump = 0.0 if q_prev is None else float(np.abs(q - q_prev).max())
        if best is None or jump < best[0]:
            best = (jump, q, room, low)
    return best

if __name__ == "__main__":
    fan = np.array([0.24, -0.10]); lift = 0.025
    z_fan = lift + K.GRILLE_SEAT + 0.016 + K.GRILLE_T / 2
    for stand in ((0.55, 0.20), (0.50, 0.24), (0.46, 0.30), (0.56, 0.12)):
        for h in (0.14, 0.16):
            z0 = h + K.GRILLE_T / 2
            for az_pick in (165, 180, 195, 210):
                for az_fan in (90, 105, 135, 150):
                    for sign in (1, -1):
                        ok, q, worst, note = True, None, 0.0, ""
                        n = 8
                        for i in range(-1, n + 1):
                            if i == -1:      # lead-in, 6 cm back
                                p, R = pose(stand, az_pick, z0, sign); p = p - 0.06 * R[:, 2]
                            else:
                                f = i / n
                                c = (1 - f) * np.array(stand) + f * fan
                                az = (1 - f) * az_pick + f * az_fan
                                z = max((1 - f) * z0 + f * z_fan, min(z0, z_fan) + 0.02 * math.sin(math.pi * f) * 0 ) + (0.02 if 0 < f < 1 else 0.0)
                                p, R = pose(c, az, z, sign)
                            g = good("left", p, R, q)
                            if g is None:
                                ok, note = False, "fails at %d/%d" % (i, n); break
                            worst = max(worst, g[0]); q = g[1]
                        if ok:
                            print("stand", stand, "h", h, "pick az", az_pick, "fan az", az_fan, "closing", sign, "OK biggest joint change %.0f deg" % math.degrees(worst), flush=True)
        print("stand", stand, "done", flush=True)
