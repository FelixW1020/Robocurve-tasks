"""helm21 gate 4: the head on a riser block: under-chin gaps and the helmet-top hold, for riser heights and head x."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as G, headgeo as H

def fr(el, az, closing):
    e, a = math.radians(el), math.radians(az)
    d = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    up = np.array([0, 0, 1.0]); h = np.cross(up, d); h /= np.linalg.norm(h); v = np.cross(d, h)
    return F.frame(d, h if closing == "h" else v)

for hx, rise in ((0.28, 0.05), (0.28, 0.08), (0.25, 0.05), (0.25, 0.08)):
    HW = H.to_world(H.head_points(), hx); HW[:, 2] += F.TOP + rise
    # the riser block itself: 14 x 14 cm
    blk = np.array([[hx + sx * 0.07, sy * 0.07, F.TOP + z] for sx in (-1, 0, 1) for sy in (-1, 0, 1) for z in np.linspace(0, rise, 4)])
    OBS = np.vstack([HW, blk])
    def gap(pts):
        return min(np.sqrt(((p[:, None] - OBS[None]) ** 2).sum(-1)).min() for p in pts.values())
    def low(pts):
        return min(p[:, 2].min() for p in pts.values()) - F.TOP
    print(f"=== head x {hx}, riser {rise}")
    zc = rise + 0.085 - 0.015          # buckle 1.5 cm under the chin's underside
    for el in (10, 0, -20):
        for az in (30, 45):
            pr = (hx - 0.072, -0.025, zc); pl = (hx - 0.072, 0.025, zc)
            rr = F.reach("right", pr, fr(el, az, "v")); rl = F.reach("left", pl, fr(el, -az, "v"))
            if not (F.ok(rr, 0.08) and F.ok(rl, 0.08)): print(f"chin el{el} az{az}: no ({rr[0]:.1f},{rr[1]:.1f},{rr[2]:.2f})"); continue
            a = G.arm_points("right", rr[3], 0.3); b = G.arm_points("left", rl[3], 0.3)
            d = G.closest(a, b)
            print(f"chin z{zc:.3f} el{el} az+-{az}: room {rr[2]:.2f}/{rl[2]:.2f} arm-arm {1000*d[0]:.0f} head/block gap {1000*gap(a):.0f}/{1000*gap(b):.0f} lowest {1000*low(a):.0f}/{1000*low(b):.0f} mm", flush=True)
    for arm, az in (("right", 45), ("left", -45)):
        for el in (-30, -45):
            out = []
            for z in (rise + 0.36, rise + 0.32, rise + 0.275):
                r = F.reach(arm, (hx - 0.075, 0.0, z), fr(el, az, "v"))
                out.append(f"z{z:.3f}:" + (f"room{r[2]:.2f},gap{1000*gap(G.arm_points(arm, r[3], 0.4)):.0f}" if F.ok(r, 0.08) else "no"))
            print(f"top rib {arm} az{az} el{el}:", " ".join(out), flush=True)
