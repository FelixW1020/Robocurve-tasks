"""The grille's direct carry with a hump over the fan's base (which stands 21 cm high): level-hand reach of the left arm."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/fan")
import path_grille as P
F, K = P.F, P.K

HUMP_TO = 0.8

def run(stand, h, az_pick, az_fan, sign, hump, fan=(0.24, -0.10), lift=0.025, n=10):
    z0 = h + K.GRILLE_T / 2
    z_fan = lift + K.GRILLE_SEAT + 0.016 + K.GRILLE_T / 2
    q, worst = None, 0.0
    for i in range(n + 1):
        f = i / n
        c = (1 - f) * np.array(stand) + f * np.array(fan)
        az = (1 - f) * az_pick + f * az_fan
        z = (1 - f) * z0 + f * z_fan
        if 0 < f < 1:
            z = max(z, hump) if 0.1 <= f <= HUMP_TO else z + 0.02
        p, R = P.pose(c, az, z, sign)
        g = P.good("left", p, R, q)
        if g is None:
            return "fails at %d/%d (centre %.2f,%.2f az %.0f z %.3f)" % (i, n, c[0], c[1], az, z)
        worst = max(worst, g[0]); q = g[1]
    return "OK biggest joint change %.0f deg" % math.degrees(worst)

if __name__ == "__main__":
    for stand in ((0.55, 0.20), (0.50, 0.24), (0.52, 0.22)):
        for h in (0.14, 0.16):
            for az_pick in (180, 195):
                for az_fan in (90, 135, 150):
                    for hump in (0.265,):
                        print("stand", stand, "h", h, "pick", az_pick, "fan", az_fan, "hump", hump, run(stand, h, az_pick, az_fan, 1, hump), flush=True)
