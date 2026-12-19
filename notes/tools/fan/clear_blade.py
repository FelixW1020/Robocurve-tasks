"""Which blade holds clear the rear grille: for a blade held at azimuth th (degrees round the fan) by a hand coming
down its slope, every IK solution of the left (or right) arm at the seated pose, with the arm's real collision
points against the rear rim, the clips, the wires and the table."""
import os, sys, math
import numpy as np
TASK = "/Users/felixwang1020/wt-fan/tasks/put-a-table-fan-back-together"
sys.path.insert(0, TASK)
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as G
import fankit as K

def obstacles(lift=0.025):
    pts = []
    for a in np.radians(np.arange(0, 360, 5)):
        c, s = math.cos(a), math.sin(a)
        for r in (K.RIM_IN, (K.RIM_IN + K.RIM_OUT) / 2, K.RIM_OUT):
            pts.append((r * c, r * s, K.RIM_Z + lift))
        for f in np.linspace(0.15, 1.0, 7):                      # the wires
            r = K.DISH[0][0] + f * (K.DISH[1][0] - K.DISH[0][0]); z = K.DISH[0][1] + f * (K.DISH[1][1] - K.DISH[0][1])
            pts.append((r * c, r * s, z + lift))
    for k in range(3):                                           # open clips
        h = K.clip_hinge(k); R = K.clip_rot(k, K.CLIP_OPEN)
        for z in (0.004, 0.010, 0.017):
            for y in (-0.012, 0.0, 0.012):
                pts.append(tuple(h + R @ np.array([0.004, y, z]) + [0, 0, lift]))
    for y in (-0.02, 0.0, 0.02):
        pts.append((K.SUPPORT_WALL[1], y, K.SUPPORT_LIP[1] + lift))
    return np.array(pts)

def hold_pose(th_deg, rho, chord_in, sign, z_tool, pitch=22.0):
    a = math.radians(th_deg); p = math.radians(pitch)
    r_hat = np.array([math.cos(a), math.sin(a), 0.0]); t_hat = np.array([-math.sin(a), math.cos(a), 0.0])
    up = np.array([0, 0, 1.0])
    chord = math.cos(p) * t_hat + math.sin(p) * up               # toward the high edge
    normal = -math.sin(p) * t_hat + math.cos(p) * up
    pos = rho * r_hat + chord_in * chord
    return np.array([pos[0], pos[1], z_tool]), F.frame(-chord, sign * normal)

if __name__ == "__main__":
    fan = np.array([float(sys.argv[1]), float(sys.argv[2]), 0.0]) if len(sys.argv) > 2 else np.array([0.24, -0.10, 0.0])
    lift = 0.025
    obs = obstacles(lift) + fan
    z_seat = lift + K.HUB_SEAT + K.HUB_H / 2 + 0.030 * math.sin(math.radians(22.0))
    print("fan", fan[:2], "tool height at seat", round(z_seat, 4))
    for arm in (sys.argv[3:] or ["left"]):
        for th in range(30, 151, 15):
            for rho in (0.075,):
                for sign in (1.0, -1.0):
                    pos, R = hold_pose(th, rho, 0.030, sign, z_seat)
                    sols = F.reach(arm, pos + fan, R, all_=True)
                    best = None
                    for pe, re, room, q in sols:
                        pts = G.arm_points(arm, q, 0.05)
                        allp = np.vstack(list(pts.values()))
                        d = np.sqrt(((allp[:, None, :] - obs[None, :, :] - [0, 0, F.TOP]) ** 2).sum(-1))
                        i = np.unravel_index(d.argmin(), d.shape)
                        low = min(float(v[:, 2].min()) for v in pts.values()) - F.TOP
                        # which link is nearest
                        names = [n for n, v in pts.items() for _ in range(len(v))]
                        cand = (float(d.min()), names[i[0]], round(low, 3), round(room, 2), np.degrees(q).round(0))
                        if best is None or cand[0] > best[0]:
                            best = cand
                    print(arm, "blade az", th, "closing", "up" if sign > 0 else "down", "solutions", len(sols),
                          "" if best is None else "clear %.0f mm (%s) lowest %.0f mm room %.2f q %s" % (1000 * best[0], best[1], 1000 * best[2], best[3], best[4]))
