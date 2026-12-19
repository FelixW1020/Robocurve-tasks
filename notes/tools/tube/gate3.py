"""Gate 3: the poses the tube task needs (cm in the table frame). Carrier axis at C; station mouth axis at M, 30 cm up."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def att(pitch_deg, yaw_deg, closing):
    p, y = math.radians(pitch_deg), math.radians(yaw_deg)
    a = (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), -math.sin(p))
    return F.frame(a, closing)

def best(arm, p, R):
    r = F.reach(arm, (p[0] / 100, p[1] / 100, p[2] / 100), R)
    return ("ok  room %.2f" % r[2]) if F.ok(r, 0.10) else ("NO  (err %.0f mm, %.0f deg, room %.2f)" % r[:3])

GRIP_UP = 9.5          # the hand's middle above the carrier's base when it holds the body
for cy in (-8, -4, 0):
    for cx in (28, 32):
        for mx in (cx + 8, cx + 12):
            print(f"\ncarrier at ({cx},{cy}), mouth at ({mx},{cy}, 30 up)")
            for nm, R in (("+x level close y", att(0, 0, (0, 1, 0))), ("+x level close -y", att(0, 0, (0, -1, 0))),
                          ("+x 15 down close y", att(15, 0, (0, 1, 0))), ("+x 15 down close -y", att(15, 0, (0, -1, 0)))):
                row = [best("right", (cx, cy, GRIP_UP), R), best("right", (cx, cy, GRIP_UP + 3), R),
                       best("right", (mx, cy, GRIP_UP + 3), R), best("right", (mx, cy, GRIP_UP + 15.5), R)]
                print(f"  right {nm:20s} grip {row[0]} | lifted {row[1]} | under mouth {row[2]} | pushed up {row[3]}")
            for nm, R in (("+x level close y", att(0, 0, (0, 1, 0))), ("+x level close -y", att(0, 0, (0, -1, 0)))):
                print(f"  left  {nm:20s} vial over the mouth (z 28) {best('left', (cx, cy, 28), R)} | vial pick (y+18, z 4) {best('left', (cx - 4, cy + 18, 4), R)}")
            for nm, R in (("-y level close x", att(0, -90, (1, 0, 0))), ("-y level close -x", att(0, -90, (-1, 0, 0))),
                          ("-y level close z", att(0, -90, (0, 0, 1))), ("+x level close z", att(0, 0, (0, 0, 1)))):
                print(f"  left  {nm:20s} lid push start (y+9, z 23.5) {best('left', (cx, cy + 9, 23.5), R)} | end (y+1) {best('left', (cx, cy + 1, 23.5), R)}")
