"""The grille's carry in two legs (back toward the robot clear of the fan's base, then across to the fan): level-hand
reach of the left arm along it, for several corner points and hold azimuths."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/fan")
import path_grille as P
F, K = P.F, P.K

def run(stand, h, az_pick, corner, az_corner, az_fan, sign, fan=(0.24, -0.10), lift=0.025, up=0.02):
    z0 = h + K.GRILLE_T / 2
    z_fan = lift + K.GRILLE_SEAT + 0.016 + K.GRILLE_T / 2
    pts = []
    n = 6
    for i in range(n + 1):
        f = i / n
        c = (1 - f) * np.array(stand) + f * np.array(corner)
        pts.append((c, (1 - f) * az_pick + f * az_corner, z0 + (up if i > 0 else 0.0)))
    for i in range(1, n + 1):
        f = i / n
        c = (1 - f) * np.array(corner) + f * np.array(fan)
        pts.append((c, (1 - f) * az_corner + f * az_fan, (1 - f) * (z0 + up) + f * (z_fan + (0.02 if i < n else 0.0))))
    q, worst = None, 0.0
    for k, (c, az, z) in enumerate(pts):
        p, R = P.pose(c, az, z, sign)
        g = P.good("left", p, R, q)
        if g is None:
            return "fails at %d/%d (centre %.2f,%.2f az %.0f z %.3f)" % (k, len(pts) - 1, c[0], c[1], az, z)
        worst = max(worst, g[0]); q = g[1]
    return "OK biggest joint change %.0f deg" % math.degrees(worst)

if __name__ == "__main__":
    for stand in ((0.55, 0.20), (0.50, 0.24)):
        for h in (0.14, 0.16):
            for az_pick in (180, 195):
                for corner in ((0.31, 0.20), (0.31, 0.16), (0.33, 0.24), (0.30, 0.12)):
                    for az_corner in (150, 165, 180):
                        for az_fan in (135, 150):
                            r = run(stand, h, az_pick, corner, az_corner, az_fan, 1)
                            if r.startswith("OK"):
                                print("stand", stand, "h", h, "pick az", az_pick, "corner", corner, az_corner, "fan az", az_fan, r, flush=True)
            print("stand", stand, h, "done", flush=True)
    print(run((0.55, 0.20), 0.14, 180, (0.31, 0.20), 165, 150, 1))
