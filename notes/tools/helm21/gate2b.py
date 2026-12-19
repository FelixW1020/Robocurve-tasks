"""helm21 reach gate 2: orientation scan at the key points round a head whose crown centre is at (hx, 0)."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def dirs():
    out = []
    for el in (-90, -60, -30, 0):          # elevation of the approach (negative = pointing down)
        for az in (0, 45, 90, 135, 180, 225, 270, 315):                # azimuth: 0 = +x (away from robot), 90 = +y (left)
            if el == -90 and az: continue
            e, a = math.radians(el), math.radians(az)
            out.append((el, az, np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])))
    return out

def scan(arm, p, tag, need=None):
    good = []
    for el, az, d in dirs():
        # closing axes: two choices perpendicular to d
        up = np.array([0, 0, 1.0]) if abs(d[2]) < 0.95 else np.array([1.0, 0, 0])
        h = np.cross(up, d); h /= np.linalg.norm(h)        # horizontal closing
        v = np.cross(d, h)                                  # the other one
        for cname, c in (("h", h), ("v", v)):
            r = F.reach(arm, p, F.frame(d, c), seeds=F.SEEDS[:7])
            if F.ok(r, 0.08):
                good.append((round(r[2], 2), el, az, cname))
    good.sort(reverse=True)
    print(flush=True, end=""); print(f"{tag:42s} {arm:5s} n={len(good):2d}", " ".join(f"el{e}/az{a}/{c}:{rm}" for rm, e, a, c in good[:7]))

for hx in (0.28,):
    print("=== head crown centre x =", hx)
    for arm, s in (("left", 1), ("right", -1)):
        scan(arm, (hx - 0.08, 0.0, 0.27), "front-top rib seated z.27", )
        scan(arm, (hx - 0.08, 0.0, 0.34), "front-top rib lifted z.34")
        scan(arm, (hx, s * 0.095, 0.22), "side band seated z.22")
        scan(arm, (hx, s * 0.095, 0.31), "side band lifted z.31")
        scan(arm, (hx + 0.09, s * 0.02, 0.21), "rear dial seated z.21")
        scan(arm, (hx - 0.07, s * 0.035, 0.075), "under chin z.075")
        scan(arm, (hx - 0.02, s * 0.08, 0.10), "beside jaw z.10")
