"""Plan G, the right hand's path: top-down on the standing timer's upper part, lifted, then swung in joint space to
the level hold (approach +y) with the wrist's roll left where both wrists have room to turn; and back down."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as G
import planG as P

R_T = 0.030


def timer_points(q, base="right"):
    """Points on the timer's surface when the right hand holds its upper part (tool point T_IN below the top face)."""
    p, R = F.fk(q, F.BASES[base])[:2]
    t = np.linspace(0, 2 * math.pi, 16, endpoint=False)
    ring = np.column_stack([R_T * np.cos(t), R_T * np.sin(t), np.zeros(16)])
    out = []
    for along in (-P.T_IN, P.H_T - P.T_IN):          # top face, bottom face (along the approach axis)
        out.append(p + (ring + [0, 0, along]) @ R.T)
    return np.vstack(out)


if __name__ == "__main__":
    centre = np.array([0.28, 0.0, 0.14])
    a = np.array([0.0, 1.0, 0.0])
    p1 = centre - (P.H_T / 2 - P.T_IN) * a
    side = {}
    seed = None
    for roll in range(-30, 181, 5):
        q, pe, re = P.side("right", centre, math.pi / 2, math.radians(roll), seed)
        if pe < 0.8 and re < 0.4:
            side[roll] = q; seed = q
    print("level hold rolls that solve:", min(side), "..", max(side), " joint6 there:", round(math.degrees(side[min(side)][5])), "..", round(math.degrees(side[max(side)][5])))
    for stand in ((0.30, -0.06), (0.26, 0.05), (0.28, 0.0)):
        p0 = np.array([stand[0], stand[1], P.H_T - P.T_IN])
        up = p0 + np.array([0.0, 0.0, 0.07])
        rows = []
        for phi in range(-150, 61, 30):
            R0 = P.frame((0, 0, -1), (math.cos(math.radians(phi)), math.sin(math.radians(phi)), 0.0))
            best = None
            for s in P.seeds("right"):
                q0, pe, re = F.solve("right", p0, R0, s, iters=300)
                if pe < 0.8 and re < 0.4:
                    qu, pe2, re2 = F.solve("right", up, R0, q0, iters=300)
                    if pe2 < 0.8 and re2 < 0.4 and (best is None or np.abs(qu - q0).max() < best[2]):
                        best = (q0, qu, np.abs(qu - q0).max())
            if best is None:
                continue
            q0, qu, _ = best
            for roll0 in (-20, -10, 0, 10):
                q1 = side.get(roll0)
                if q1 is None:
                    continue
                # swing in joint space; watch the table and the timer
                low, tlow, selfc = 9.0, 9.0, 9.0
                for k in range(0, 21):
                    q = qu + (q1 - qu) * k / 20
                    pts = G.arm_points("right", q, 0.64)
                    low = min(low, min(float(v[:, 2].min()) for v in pts.values()) - F.TOP)
                    tp = timer_points(q)
                    tlow = min(tlow, float(tp[:, 2].min()) - F.TOP)
                    for n in ("link2", "link3", "link4"):
                        d = np.sqrt(((pts[n][:, None] - tp[None]) ** 2).sum(-1)).min()
                        selfc = min(selfc, float(d))
                rows.append((float(np.abs(q1 - qu).max()), phi, roll0, low, tlow, selfc, q1[5]))
        rows.sort()
        for dq, phi, roll0, low, tlow, selfc, q6 in rows[:6]:
            print(f"stand {stand}: top-down closing {phi:+4d}, level roll {roll0:+3d}: largest joint swing {math.degrees(dq):5.1f} deg, arm over table {1000*low:4.0f} mm, timer over table {1000*tlow:4.0f} mm, timer to arm {1000*selfc:4.0f} mm, joint6 at level {math.degrees(q6):+5.0f}")
