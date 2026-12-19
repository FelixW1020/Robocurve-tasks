"""frame23 gate 1b: layout choice and the remaining poses. Usage: PYTHONPATH=<yampkg> python gate2.py"""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
def best(arm, p, appr, closings):
    b = None
    for cl in closings:
        try: r = F.reach(arm, np.array(p, float), F.frame(appr, cl))
        except Exception: continue
        g = F.ok(r, 0.05)
        if b is None or (g, r[2]) > (b[0], b[1]): b = (g, r[2], r[0], r[1])
    return ("ok%.2f" % b[1]) if b[0] else ("NO(%.0f,%.0f)" % (b[2], b[3]))
OX, OY, RW = 0.1302, 0.1619, 0.03175
X, Y = ((1, 0, 0), (-1, 0, 0)), ((0, 1, 0), (0, -1, 0))
def lean(deg, about):   # approach leaning: about 'y+' tips the fingertips toward +x
    a = math.radians(deg)
    return {"x+": (math.sin(a), 0, -math.cos(a)), "x-": (-math.sin(a), 0, -math.cos(a)), "y+": (0, math.sin(a), -math.cos(a)), "y-": (0, -math.sin(a), -math.cos(a))}[about]
for cx in (0.29, 0.31, 0.33):
    print(f"== centre x {cx}: outer x {cx-OX:.3f}..{cx+OX:.3f}")
    mx = OX - RW / 2
    for arm in ("left", "right"):
        sg = 1 if arm == "left" else -1
        far0 = [best(arm, (cx + mx, sg * y, 0.014), (0, 0, -1), X) for y in (0.0, 0.05, 0.10)]
        far20 = [best(arm, (cx + mx, sg * y, 0.014), lean(20, "x+"), X + Y) for y in (0.0, 0.05, 0.10)]
        farside = [best(arm, (cx + mx, sg * y, 0.014), lean(25, "y+" if arm == "right" else "y-"), X) for y in (0.0, 0.05, 0.10)]
        near = [best(arm, (cx - mx, sg * y, 0.014), (0, 0, -1), X) for y in (0.0, 0.05, 0.10)]
        side = [best(arm, (cx + dx, sg * (OY - RW / 2), 0.014), (0, 0, -1), Y) for dx in (-0.05, 0.0, 0.05)]
        # pushing an open far rail shut from beyond it, fingertip 30 mm up
        beyond = [best(arm, (cx + OX + 0.012, sg * y, 0.03), ap, X + Y) for y in (0.0, 0.06) for ap in ((0, 0, -1), lean(30, "x+"))]
        # a forward-pointing hand pitched down, holding the new sign's near edge over the frame
        hold = [f"{pd}:" + best(arm, (cx - 0.108 + 0.02, sg * 0.0, z), (math.cos(math.radians(pd)), 0, -math.sin(math.radians(pd))), ((0, 0, 1), (0, 0, -1)))
                for pd, z in ((30, 0.125), (20, 0.09), (12, 0.06), (45, 0.17))]
        hold2 = [f"{pd}:" + best(arm, (cx - 0.108 + 0.02, sg * 0.06, z), (math.cos(math.radians(pd)), 0, -math.sin(math.radians(pd))), ((0, 0, 1), (0, 0, -1)))
                 for pd, z in ((30, 0.125), (20, 0.09), (12, 0.06))]
        print(f"  {arm:5s} far down {far0} lean20 {far20} side-lean25 {farside}\n        near {near} own side {side} beyond-far {beyond}\n        hold sign y0 {hold} y6 {hold2}")
