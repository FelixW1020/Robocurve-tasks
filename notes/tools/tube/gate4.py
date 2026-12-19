"""Gate 4: one pitch for the vial hand from pick (vial standing on the counter) to over the carrier's mouth."""
import sys, math
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def att(pitch_deg, yaw_deg, closing):
    p, y = math.radians(pitch_deg), math.radians(yaw_deg)
    return F.frame((math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), -math.sin(p)), closing)

def best(arm, p, R):
    r = F.reach(arm, (p[0] / 100, p[1] / 100, p[2] / 100), R)
    return ("ok %.2f" % r[2]) if F.ok(r, 0.10) else "NO"

cx, cy = 30, -8
for pitch in (0, 15, 30, 45):
    for cl in ((0, -1, 0), (0, 1, 0)):
        R = att(pitch, 0, cl)
        picks = {f"({vx},{vy})": best("left", (vx, vy, 4.5), R) for vx, vy in ((26, 12), (30, 12), (34, 12), (30, 6), (34, 6), (38, 10))}
        print(f"left pitch {pitch:2d} close {cl}: over mouth z28 {best('left', (cx, cy, 28), R)}, z31 {best('left', (cx, cy, 31), R)} | picks {picks}")
