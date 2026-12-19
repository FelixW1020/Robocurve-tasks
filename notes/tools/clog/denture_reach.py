"""Can the arms hold an upper denture by the back of its palate and bring a brush's bristles onto it from every side?"""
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

if __name__ == "__main__":
    BRUSH, BRISTLE = 0.09, 0.011
    for hz in (0.16, 0.20):
        for hx in (0.30, 0.34):
            H = np.array([hx, 0.07, hz])                       # the holding hand's tool point (palate's back), above the table
            C = H + (0.0, -0.03, 0.0)                          # the denture's middle
            lean = math.radians(80)
            aL = (0.0, -math.sin(lean), -math.cos(lean))
            holds = {"teeth down": frame_xz((0, 0, 1), aL), "teeth up": frame_xz((0, 0, -1), aL)}
            # brush poses: name -> (bristle direction = tool x, approach = tool z, where the bristle tips touch)
            poses = {"bristles down (level +y)": ((0, 0, -1), (0, math.sin(math.radians(85)), -math.cos(math.radians(85))), C + (0, 0, 0.012)),
                     "bristles +x (down hand)": ((1, 0, 0), (0, 0, -1), C + (-0.033, 0, 0.0)),
                     "bristles -y (down hand)": ((0, -1, 0), (0, 0, -1), C + (0, 0.012, 0.004)),
                     "bristles +y (down hand)": ((0, 1, 0), (0, 0, -1), C + (0, -0.028, 0.0)),
                     "bristles +y (level +x, hanging)": ((0, 1, 0), (math.sin(math.radians(85)), 0, -math.cos(math.radians(85))), C + (0, -0.028, 0.0)),
                     "bristles -x (down hand)": ((-1, 0, 0), (0, 0, -1), C + (0.033, 0, 0.0)),
                     "bristles -x (level +y, hanging)": ((-1, 0, 0), (0, math.sin(math.radians(85)), -math.cos(math.radians(85))), C + (0.033, 0, 0.0))}
            print(f"== hold at {H} (above table)")
            qs = {}
            for hn, RL in holds.items():
                q, r = solve("left", H, RL)
                qs[hn] = q
                print(f"   hold {hn}: {'ok' if q is not None else 'NO'} room {r[2]:.2f} err {r[0]:.1f}mm/{r[1]:.1f}deg")
            for pn, (bx, az, tip) in poses.items():
                RR = frame_xz(bx, az)
                head = np.asarray(tip) - BRISTLE * RR[:, 0]            # the head's middle is behind the bristle tips
                tcp = head - BRUSH * np.cross(RR[:, 0], RR[:, 2])      # the head is 9 cm from the grip along x_t cross z_t
                q, r = solve("right", tcp, RR)
                out = f"   {pn:34s} grip at {np.round(tcp, 3)}: {'ok' if q is not None else 'NO'} room {r[2]:.2f} err {r[0]:.1f}mm/{r[1]:.1f}deg"
                if q is not None:
                    for hn, ql in qs.items():
                        if ql is not None:
                            d, na, nb = A.closest(A.arm_points("left", ql, 0.1), A.arm_points("right", q, 0.15))
                            out += f" | arms {hn} {d*1000:.0f}mm ({na}/{nb})"
                print(out)
