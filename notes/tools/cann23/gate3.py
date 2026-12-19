"""cann23 gate 3: yawed hands (pointing in toward the head) along the wrap; pick poses."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def st(arm, p, R):
    r = F.reach(arm, p, R)
    return ("ok%.2f" % r[2]) if F.ok(r, 0.05) else ("lim%.2f" % r[2] if r[0] < 1 and r[1] < 1 else "--    ")

def R(pitch, yaw, sign):
    """left hand (sign +1): pointing +x turned yaw deg toward -y, pitched down; fingers one above the other."""
    a, b = math.radians(pitch), math.radians(yaw)
    ap = np.array((math.cos(a) * math.cos(b), -sign * math.cos(a) * math.sin(b), -math.sin(a)))
    return F.frame(ap, (0, 0, -sign))

WP = {"nose20": (0.240, 0.203, 0.148), "pre": (0.235, 0.203, 0.133), "cheek": (0.29, 0.15, 0.20), "aboveear": (0.345, 0.105, 0.245),
      "W3": (0.39, 0.085, 0.245), "W4": (0.39, 0.085, 0.165), "W4b": (0.385, 0.08, 0.14), "out": (0.40, 0.16, 0.20)}
for pitch in (10, 20, 35, 50):
    for yaw in (20, 40, 55, 70, 85):
        print(f"pitch{pitch:2d} yaw{yaw:2d} ", " ".join(f"{k}:{st('left', p, R(pitch, yaw, 1))}/{st('right', (p[0], -p[1], p[2]), R(pitch, yaw, -1))}" for k, p in WP.items()))
print("pick, straight down, closing along x, at (xb, +-0.205, 0.04) and lift to 0.12")
for xb in (0.14, 0.17, 0.20):
    for z in (0.04, 0.12, 0.18):
        print(f" xb{xb} z{z}", st("left", (xb, 0.205, z), F.frame((0, 0, -1), (1, 0, 0))), st("left", (xb, 0.205, z), F.frame((0, 0, -1), (-1, 0, 0))),
              st("right", (xb, -0.205, z), F.frame((0, 0, -1), (1, 0, 0))), st("right", (xb, -0.205, z), F.frame((0, 0, -1), (-1, 0, 0))))
print("pitching 90 -> 20 at (0.20, +-0.205, 0.13): closing stays in the x-z plane")
for pitch in (90, 75, 60, 45, 30, 20):
    a = math.radians(pitch)
    for sgn in (1, -1):
        cl = (math.sin(a) * sgn, 0, math.cos(a) * sgn)
        print(f" pitch{pitch} close{sgn:2d}", st("left", (0.20, 0.205, 0.13), F.frame((math.cos(a), 0, -math.sin(a)), cl)), st("right", (0.20, -0.205, 0.13), F.frame((math.cos(a), 0, -math.sin(a)), cl)))
