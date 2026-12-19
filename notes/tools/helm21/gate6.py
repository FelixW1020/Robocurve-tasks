"""Two hands on the helmet's rim band at its sides: reach from a stand at the right of the head, up, across and down onto the head."""
import sys, math, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as G

def fr(el, az):
    e, a = math.radians(el), math.radians(az)
    d = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    h = np.cross([0, 0, 1.0], d); h /= np.linalg.norm(h)
    return F.frame(d, np.cross(d, h))

RISE, RIM = 0.060, 0.203
HX = 0.28
for hy_stand in (-0.24, 0.0):
  for sx in (0.25,):
    for gx, gy in ((-0.02, 0.095), (0.03, 0.095), (-0.05, 0.090)):
        for el, az in ((-30, 45), (-15, 45), (-30, 60), (-15, 30), (0, 45), (-30, 90), (-45, 60)):
            way = [("stand", (sx, hy_stand, 0.085)), ("stand up", (sx, hy_stand, 0.085 + 0.09)), ("high over stand", (sx, hy_stand, RISE + RIM + 0.09)),
                   ("high over head", (HX, 0.0, RISE + RIM + 0.09)), ("seated", (HX, 0.0, RISE + RIM))]
            out, bad = [], False
            for name, c in way:
                rooms = []
                for arm, s in (("left", 1), ("right", -1)):
                    p = (c[0] + gx, c[1] + s * gy, c[2] + 0.013)
                    r = F.reach(arm, p, fr(el, -s * az), seeds=F.SEEDS[:8])
                    rooms.append(r[2] if (r[0] < 1 and r[1] < 1) else -1)
                out.append(f"{name}:{rooms[0]:.2f}/{rooms[1]:.2f}")
                bad |= min(rooms) < 0.05
            if not bad or hy_stand == 0.0:
                print(f"stand y{hy_stand} grip ({gx},{gy}) el{el} az{az}:", " ".join(out), "OK" if not bad else "", flush=True)
