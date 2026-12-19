"""Gate 5: the right hand holding the carrier from the right (approach toward +y, yawed), so the left arm can cross in front."""
import sys, math
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def att(pitch_deg, yaw_deg, flip):
    p, y = math.radians(pitch_deg), math.radians(yaw_deg)
    a = (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), -math.sin(p))
    c = (-math.sin(y), math.cos(y), 0.0)
    return F.frame(a, tuple(flip * v for v in c))

def best(p, R):
    r = F.reach("right", (p[0] / 100, p[1] / 100, p[2] / 100), R)
    return ("ok %.2f" % r[2]) if F.ok(r, 0.10) else "NO"

for yaw in (90, 70, 50, 30):
    for pitch in (0, 15):
        for flip in (1, -1):
            R = att(pitch, yaw, flip)
            row = [best(p, R) for p in ((27, -8, 7.5), (27, -8, 9.0), (41, -8, 12.7), (41, -8, 23.5), (28.5, -6.5, 7.5))]
            if "ok" in " ".join(row):
                print(f"yaw {yaw} pitch {pitch} flip {flip:2d}: grip {row[0]} | lifted {row[1]} | under mouth {row[2]} | pushed up {row[3]} | lot B grip {row[4]}")
