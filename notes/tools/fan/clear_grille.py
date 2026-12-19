"""Where the left hand can take the front grille by its rim (level hand, a finger above and below) at the rack and
at the fan: IK solutions with the arm's real shape above the table."""
import os, sys, math
import numpy as np
TASK = "/Users/felixwang1020/wt-fan/tasks/put-a-table-fan-back-together"
sys.path.insert(0, TASK)
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as G
import fankit as K

def level(az_deg, sign, tip=None):
    a = math.radians(az_deg)
    out = np.array([math.cos(a), math.sin(a), 0.0])
    return F.frame(-out, (0, 0, sign)), out

def best(arm, pos, R):
    sols = F.reach(arm, pos, R, all_=True)
    b = None
    for pe, re, room, q in sols:
        pts = G.arm_points(arm, q, 0.36)
        low = min(float(v[:, 2].min()) for v in pts.values()) - F.TOP
        if b is None or low > b[0]:
            b = (low, room, q)
    return b

if __name__ == "__main__":
    fan = np.array([0.24, -0.10]); lift = 0.025
    rad = K.RIM_IN + K.BAND_T + 0.014
    print("AT THE FAN: hold azimuth, tool z (seat+16 mm): lowest arm point, joint room")
    z_fan = lift + K.GRILLE_SEAT + 0.016 + K.GRILLE_T / 2
    for az in (90, 105, 120, 135, 150):
        for sign in (1, -1):
            R, out = level(az, sign)
            row = []
            for dz in (0.0, 0.03):
                b = best("left", (fan[0] + rad * out[0], fan[1] + rad * out[1], z_fan + dz), R)
                row.append("--" if b is None else "low %.0f room %.2f" % (1000 * b[0], b[1]))
            print("  az", az, "closing", sign, " | ".join(row))
    for rack_h in (0.10, 0.12):
        z = rack_h + K.GRILLE_T / 2
        for (gx, gy) in ((0.22, 0.46), (0.26, 0.44), (0.30, 0.40)):
            print("AT THE RACK (%.2f, %.2f) height %.2f: world azimuth of the hold" % (gx, gy, rack_h))
            for az in (180, 195, 210, 225, 240, 255):
                for sign in (1, -1):
                    R, out = level(az, sign)
                    row = []
                    for dz, back in ((0.0, 0.07), (0.0, 0.0), (0.06, 0.0)):
                        b = best("left", (gx + (rad + back) * out[0], gy + (rad + back) * out[1], z + dz), R)
                        row.append("--" if b is None else "low %.0f" % (1000 * b[0]))
                    print("  az", az, "closing", sign, " | ".join(row))
