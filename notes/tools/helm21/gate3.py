"""helm21 gate 3: both hands under the chin at once, and one hand on the helmet's top over the head: arm-arm and arm-head gaps."""
import sys, math, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as G, headgeo as H

hx = 0.28
HEADW = H.to_world(H.head_points(), hx)
HEADW[:, 2] += F.TOP
def gap_to_head(pts):
    best = 9
    for n, p in pts.items():
        d = np.sqrt(((p[:, None] - HEADW[None]) ** 2).sum(-1)).min(); best = min(best, d)
    return best

def fr(el, az, closing):
    e, a = math.radians(el), math.radians(az)
    d = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    up = np.array([0, 0, 1.0]); h = np.cross(up, d); h /= np.linalg.norm(h); v = np.cross(d, h)
    return F.frame(d, h if closing == "h" else v)

print("under the chin: buckle halves 7 cm apart, then 4 cm apart (mated: tool points on each half's middle)")
for sep in (0.025,):
    for z in (0.06, 0.075):
        for el in (0, -20):
            for azr in (0, 30, 45, 60):
                for cl in ("v", "h"):
                    pr = (hx - 0.070, -sep, z); pl = (hx - 0.070, sep, z)
                    rr = F.reach("right", pr, fr(el, azr, cl)); rl = F.reach("left", pl, fr(el, -azr, cl))
                    if not (F.ok(rr, 0.08) and F.ok(rl, 0.08)): continue
                    a = G.arm_points("right", rr[3], 0.3); b = G.arm_points("left", rl[3], 0.3)
                    d = G.closest(a, b)
                    print(f"sep{sep} z{z} el{el} az+-{azr} {cl}: room {rr[2]:.2f}/{rl[2]:.2f} arm-arm {1000*d[0]:.0f} mm ({d[1]},{d[2]}) head gap R {1000*gap_to_head(a):.0f} L {1000*gap_to_head(b):.0f} mm", flush=True)

print("one hand on the helmet's front-top rib, over the face: gap to the head as it comes down (helmet not modelled)")
for arm, az in (("right", 45), ("right", 0), ("left", -45)):
    for el in (-30, -45):
        for z in (0.34, 0.30, 0.27):
            p = (hx - 0.075, 0.0, z)
            r = F.reach(arm, p, fr(el, az, "v"))
            if not F.ok(r, 0.08): print(arm, az, el, z, "no"); continue
            a = G.arm_points(arm, r[3], 0.4)
            print(f"{arm} az{az} el{el} z{z}: room {r[2]:.2f} head gap {1000*gap_to_head(a):.0f} mm", flush=True)
