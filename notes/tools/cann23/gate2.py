"""cann23 gate 2: left hand with flipped closing; slider pinch under the chin; tube press on the tray."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def st(arm, p, R):
    r = F.reach(arm, p, R)
    return ("ok%.2f" % r[2]) if F.ok(r, 0.05) else ("lim%.2f" % r[2] if r[0] < 1 and r[1] < 1 else "--    ")

def R(pitch, yaw, close):
    a, b = math.radians(pitch), math.radians(yaw)
    ap = np.array((math.cos(a) * math.cos(b), -math.cos(a) * math.sin(b), -math.sin(a)))
    if close in ("z", "-z"):
        c = np.array((0, 0, 1.0)) * (1 if close == "z" else -1)
    else:
        c = np.array((-ap[1], ap[0], 0.0)) * (1 if close == "y" else -1)
    return F.frame(ap, c)

print("LEFT wrap path, closing -z (yaw>0 = toward the centre)")
WP = {"nose16": (0.246, 0.16, 0.153), "nose7": (0.246, 0.07, 0.153), "cheek": (0.30, 0.12, 0.20), "aboveear": (0.345, 0.095, 0.24),
      "behindhi": (0.41, 0.085, 0.24), "behindlo": (0.41, 0.085, 0.16), "behindlo2": (0.41, 0.085, 0.12)}
for pitch in (20, 35, 50, 65):
    for yaw in (0, 20, 35):
        print(f" pitch{pitch} yaw{yaw:3d} ", " ".join(f"{k}:{st('left', p, R(pitch, yaw, '-z'))}/{st('right', (p[0], -p[1], p[2]), R(pitch, -yaw, 'z'))}" for k, p in WP.items()))
print("SLIDER pinch in front of the neck, hand pointing +x, closing across y; z 4..11 cm at x 0.27, y 0")
for arm in ("left", "right"):
    for close in ("y", "-y"):
        for pitch in (-20, 0, 20, 40):
            for yaw in (-30, 0, 30):
                row = " ".join(st(arm, (0.27, 0.0, z), R(pitch, yaw, close)) for z in (0.04, 0.06, 0.08, 0.10, 0.115))
                if "ok" in row:
                    print(f" {arm:5s} close{close:2s} pitch{pitch:3d} yaw{yaw:4d}  {row}")
print("PRESS on the tube on the tray: straight-down closed fingers at (0.16..0.22, +-0.04, 0.045)")
for arm, y in (("left", 0.04), ("right", -0.04)):
    for cl in ((1, 0, 0), (0, 1, 0)):
        print(f" {arm} close{cl} ", " ".join(st(arm, (x, y, 0.045), F.frame((0, 0, -1), cl)) for x in (0.14, 0.18, 0.22)))
