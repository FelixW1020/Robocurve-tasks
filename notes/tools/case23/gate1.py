"""Offline reach and arm-clearance gate for the tuck-box task. Heights are above the table top (m)."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as G
TIP = 0.013
def rot(pitch_deg, closing=(0, -1, 0)):
    a = math.radians(pitch_deg)            # + : the hand's body leans toward the robot? no: approach tilts toward +x
    return F.frame((math.sin(a), 0, -math.cos(a)), closing)
def tool(tip, R):                           # tool point that puts the fingertips' end at tip
    return np.asarray(tip, float) - TIP * R[:, 2]
def rch(arm, tip, pitch, closing=(0, -1, 0)):
    R = rot(pitch, closing); r = F.reach(arm, tool(tip, R), R)
    return r
print("A right hand, closing along y, fingertip ends 1 mm above the table")
for pitch in (0, -20, -35):
    print("  pitch", pitch, [(x, "ok" if F.ok(r := rch("right", (x, 0, 0.001), pitch)) else "NO", round(r[2], 2)) for x in (0.14, 0.17, 0.22, 0.30, 0.345)])
print("B left hand, closing along y")
for pitch in (0, 20, 35, 45):
    for z in (0.001, 0.045, 0.07):
        print("  pitch", pitch, "z", z, [(x, "ok" if F.ok(r := rch("left", (x, 0, z), pitch)) else "NO", round(r[2], 2)) for x in (0.27, 0.36, 0.385, 0.42)])
print("C pair clearance: right pusher at the mouth x 0.342 (gap 50 mm), left on the box (gap 66 mm)")
for xl in (0.365, 0.385, 0.415):
    for pr in (0, -20, -35):
        for pl in (0, 20, 35, 45):
            r, l = rch("right", (0.342, 0, 0.0015), pr), rch("left", (xl, 0, 0.003), pl)
            if not (F.ok(r) and F.ok(l)):
                continue
            d = G.closest(G.arm_points("right", r[3], 0.53), G.arm_points("left", l[3], 0.70))
            print(f"  left x {xl} pitch R {pr} L {pl}: closest {1000*d[0]:.0f} mm ({d[1]} / {d[2]})")
print("D squaring the ends: right at the near end x 0.175, left at the far end x 0.266")
for pr in (0, -20, -35):
    for pl in (0, 20, 35):
        r, l = rch("right", (0.1745, 0, 0.0015), pr), rch("left", (0.2665, 0, 0.0015), pl)
        if F.ok(r) and F.ok(l):
            d = G.closest(G.arm_points("right", r[3], 0.53), G.arm_points("left", l[3], 0.53))
            print(f"  pitch R {pr} L {pl}: closest {1000*d[0]:.0f} mm ({d[1]} / {d[2]})")
print("E closing the flap: right hand pointing forward and down, fingertip under the flap; left holding the mouth end up")
for a in (30, 45, 60):
    R = F.frame((math.cos(math.radians(a)), 0, -math.sin(math.radians(a))), (0, -1, 0))
    for tip in ((0.31, 0, 0.02), (0.33, 0, 0.05), (0.345, 0, 0.075)):
        r = F.reach("right", tool(tip, R), R)
        l = rch("left", (0.365, 0, 0.045), 0)
        d = G.closest(G.arm_points("right", r[3], 0.0), G.arm_points("left", l[3], 0.70)) if F.ok(r) and F.ok(l) else (9, "", "")
        print(f"  down {a} deg tip {tip}: right {'ok' if F.ok(r) else 'NO'} room {r[2]:.2f}; left {'ok' if F.ok(l) else 'NO'}; closest {1000*d[0]:.0f} mm ({d[1]} / {d[2]})")
