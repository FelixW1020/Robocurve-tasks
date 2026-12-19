"""Offline gate for the rebar-cap task: can a hand take a real impalement cap by its neck (no added grip), turn it
mouth-down and seat it on a vertical bar, clear of the cap's own 4 in plate, the table, the board and the next cap?
Cap: 101.6 mm square plate 13 mm thick, round neck 57 mm long, 37 mm across at the plate and 34 mm at the mouth
(4 x 4 x 2.75 in from a listing; the split between plate and neck is read off the maker's photo)."""
import math, sys
import numpy as np
T = "/Users/felixwang1020/benchmark-tasks/notes/tools"
for p in (T, T + "/clog", T + "/shade", T + "/rebar"):
    sys.path.insert(0, p)
import fastik as F
import dense as D
from reach1 import frame, SEEDS

PL, PT, NL = 0.1016, 0.013, 0.057
NECK_D = 0.0355
GRIP = 0.012            # tool point above the mouth, along the neck
ALPHA = math.degrees(math.atan((PL / 2 - 0.017) / NL))   # tilt of a cap lying on a plate edge and its mouth rim

def cap_frame(p, lean, delta):
    """Cap axes for a hand at lean (deg, toward +x) holding the neck; u points from the mouth to the plate."""
    a = math.radians(lean + delta)
    m = np.array([-math.cos(a), 0.0, -math.sin(a)])     # mouth direction
    u = -m
    y = np.array([0.0, 1.0, 0.0])
    v = np.cross(u, y)
    return u, y, v

def plate_clear(pts, p, u, y, v, margin=0.0):
    """Smallest distance (m) from points to the plate box; negative means inside."""
    c = p + u * (NL - GRIP + PT / 2)
    d = pts - c
    q = np.stack([np.abs(d @ u) - PT / 2, np.abs(d @ y) - PL / 2, np.abs(d @ v) - PL / 2], 1)
    out = np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0)
    return float(out.min())

def solve(arm, pos, lean, seed=None):
    best = None
    for flip in (False, True):
        for s in ([seed] if seed is not None else []) + SEEDS:
            q, pe, re = F.solve(arm, pos, frame(lean, flip), s, iters=120)
            if pe < 1.0 and re < 1.0:
                return q, flip
    return None, None

def report(tag, arm, pos, lean, delta, seed=None, extra=()):
    q, flip = solve(arm, pos, lean, seed)
    if q is None:
        print(f"{tag}: NO IK at {np.round(pos,3)} lean {lean}"); return None
    hp = D.hand_points(arm, q, NECK_D / 0.0939)
    p = np.array(pos, float); p[2] += F.TOP if False else 0.0
    u, y, v = cap_frame(np.array(pos, float), lean, delta)
    allp = np.vstack(list(hp.values()))
    # fastik positions are relative to the table top and base midpoint; dense points are in the same frame as fk
    ptool = F.fk(np.asarray(q, float), F.BASES[arm])[0]
    off = ptool - np.array(pos, float)
    P = np.array(pos, float)
    res = {k: plate_clear(vv - off, P, u, y, v) for k, vv in hp.items()}
    zmin = {k: float((vv - off)[:, 2].min()) for k, vv in hp.items()}
    msg = f"{tag}: lean {lean:5.1f} plate clearance mm " + " ".join(f"{k} {res[k]*1000:6.1f}" for k in res) + " | lowest z mm " + " ".join(f"{k} {zmin[k]*1000:6.1f}" for k in zmin)
    for name, fn in extra:
        msg += f" | {name} {fn(allp - off)*1000:6.1f}"
    lim = np.minimum(np.asarray(q) - F.LOWER, F.UPPER - np.asarray(q)).min()
    print(msg + f" | joint room {math.degrees(lim):5.1f} deg", flush=True)
    return q

def box_clear(c, half):
    c = np.array(c, float); half = np.array(half, float)
    def fn(pts):
        q = np.abs(pts - c) - half
        return float((np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0)).min())
    return fn

if __name__ == "__main__":
    print(f"lying tilt {ALPHA:.1f} deg")
    arm = "right"
    BAR_TOP, BX = 0.160, 0.33
    for by, cy in ((-0.20, -0.20), (-0.06, -0.06), (0.08, 0.02)):
        print(f"== bar at y {by:+.2f}, cap picked up at y {cy:+.2f}")
        delta = 5.0
        lean0 = ALPHA - delta
        # tool point on the lying cap: neck axis, GRIP from the mouth; mouth rim on the table at x0
        x_mouth = 0.17
        a = math.radians(ALPHA)
        axis_h = 0.017 * math.cos(a)        # height of the axis at the mouth
        pick = (x_mouth + GRIP * math.cos(a), cy, axis_h + GRIP * math.sin(a))
        q = report("pick ", arm, pick, lean0, delta)
        # lift and turn
        for lean, z in ((40, 0.10), (60, 0.16), (85, 0.19)):
            x = pick[0] + (BX - pick[0]) * (lean - lean0) / (85 - lean0)
            q = report("turn ", arm, (x, cy + (by - cy) * (lean - lean0) / (85 - lean0), z), lean, delta, q)
        board = box_clear((BX, 0.0, 0.0095), (0.05, 0.30, 0.0095))
        nb = [("board", board)]
        for ny in (-0.20, -0.06, 0.08):
            if abs(ny - by) > 0.01:
                # a seated neighbour's plate: centre at bar top + insert offset
                nb.append((f"cap@{ny:+.2f}", box_clear((BX, ny, BAR_TOP + 0.0065), (PL / 2, PL / 2, PT / 2))))
                nb.append((f"neck@{ny:+.2f}", box_clear((BX, ny, BAR_TOP - NL / 2), (0.019, 0.019, NL / 2))))
        z_over = BAR_TOP + 0.015 + GRIP
        z_seat = BAR_TOP - (NL - 0.005) + GRIP       # bore 52 mm deep to the insert
        q = report("over ", arm, (BX, by, z_over), 85, delta, q, nb)
        q = report("seat ", arm, (BX, by, z_seat), 85, delta, q, nb)
        q = report("back ", arm, (BX - 0.06, by, z_seat), 85, delta, q, nb)
