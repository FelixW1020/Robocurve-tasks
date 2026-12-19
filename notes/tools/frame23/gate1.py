"""frame23 gate 1: reach for a snap frame (8.5 x 11 in sign, 1 1/4 in rails, outer 10.25 x 12.75 in) lying loose on the table.
x away from the robot, y left, z above the table. Usage: PYTHONPATH=<yampkg> python gate1.py"""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
RW = 0.03175            # rail width
OV = 0.0095             # overlap on the sign
def best(arm, p, appr, closings):
    b = None
    for cl in closings:
        try: r = F.reach(arm, np.array(p, float), F.frame(appr, cl))
        except Exception: continue
        g = F.ok(r, 0.05)
        if b is None or (g, r[2]) > (b[0], b[1]): b = (g, r[2], r[0], r[1])
    return ("ok%.2f" % b[1]) if b[0] else ("NO(%.0f,%.0f)" % (b[2], b[3]))
def rot(appr, axis, deg):
    a = math.radians(deg); ax = np.array(axis, float); v = np.array(appr, float)
    return v * math.cos(a) + np.cross(ax, v) * math.sin(a) + ax * (ax @ v) * (1 - math.cos(a))
for name, SX, SY in (("landscape (11 in along y)", 0.2159, 0.2794), ("portrait (11 in along x)", 0.2794, 0.2159)):
    for cx in (0.34, 0.38):
        ox, oy = SX / 2 + RW - OV, SY / 2 + RW - OV          # outer half sizes
        mx, my = ox - RW / 2, oy - RW / 2                    # rail centre lines
        print(f"== {name}, centre x {cx}: outer x {cx-ox:.3f}..{cx+ox:.3f}, y +-{oy:.3f}")
        z = 0.012
        for arm in ("left", "right"):
            near = [best(arm, (cx - mx, y, z), (0, 0, -1), ((1, 0, 0), (-1, 0, 0))) for y in (-0.08, 0, 0.08)]
            far = [best(arm, (cx + mx, y, z), (0, 0, -1), ((1, 0, 0), (-1, 0, 0))) for y in (-0.08, 0, 0.08)]
            sg = 1 if arm == "left" else -1
            own = [best(arm, (cx + dx, sg * my, z), (0, 0, -1), ((0, 1, 0), (0, -1, 0))) for dx in (-0.06, 0, 0.06)]
            opp = [best(arm, (cx + dx, -sg * my, z), (0, 0, -1), ((0, 1, 0), (0, -1, 0))) for dx in (-0.06, 0, 0.06)]
            # tilted 35 deg with the rail (rail swings outward): near rail swings toward -x
            neart = best(arm, (cx - mx - 0.008, 0, z + 0.012), rot((0, 0, -1), (0, 1, 0), 35), ((1, 0, 0), (-1, 0, 0)))
            fart = best(arm, (cx + mx + 0.008, 0, z + 0.012), rot((0, 0, -1), (0, 1, 0), -35), ((1, 0, 0), (-1, 0, 0)))
            print(f"  {arm:5s} pinch near {near} far {far} own side {own} other side {opp} | tilted near {neart} far {fart}")
        # flip about the near edge: far open rail pinched, hand ends level pointing +x
        R = 2 * ox
        for arm in ("left", "right"):
            out = []
            for phi in (0, 30, 60, 90, 105):
                a = math.radians(phi)
                # grip point 20 mm up the open far rail (plate normal to the frame at the far edge)
                px = cx - ox + R * math.cos(a) - 0.02 * math.sin(a); pz = R * math.sin(a) + 0.02 * math.cos(a) + 0.008
                appr = (math.sin(a), 0, -math.cos(a))
                out.append(f"{phi}:" + best(arm, (px, 0.0, pz), appr, ((0, 1, 0), (0, -1, 0), (math.cos(a), 0, math.sin(a)), (-math.cos(a), 0, -math.sin(a)))))
            print(f"  flip about near edge, {arm:5s}: {out}")
        # flip about the far edge: near rail pinched, hand ends pointing -x
        for arm in ("left", "right"):
            out = []
            for phi in (0, 30, 60, 90, 105):
                a = math.radians(phi)
                px = cx + ox - R * math.cos(a) + 0.02 * math.sin(a); pz = R * math.sin(a) + 0.02 * math.cos(a) + 0.008
                appr = (-math.sin(a), 0, -math.cos(a))
                out.append(f"{phi}:" + best(arm, (px, 0.0, pz), appr, ((0, 1, 0), (0, -1, 0), (math.cos(a), 0, -math.sin(a)), (-math.cos(a), 0, math.sin(a)))))
            print(f"  flip about far edge,  {arm:5s}: {out}")
        # flip about the left edge (y = +oy): right rail pinched by the right hand, ends pointing +y
        Ry = 2 * oy
        for arm in ("right", "left"):
            out = []
            for phi in (0, 30, 60, 90, 105):
                a = math.radians(phi)
                py = oy - Ry * math.cos(a) + 0.02 * math.sin(a); pz = Ry * math.sin(a) + 0.02 * math.cos(a) + 0.008
                if arm == "left": py = -py
                appr = (0, (1 if arm == "right" else -1) * math.sin(a), -math.cos(a))
                out.append(f"{phi}:" + best(arm, (cx, py, pz), appr, ((1, 0, 0), (-1, 0, 0))))
            print(f"  flip about the far side edge, {arm:5s}: {out}")
