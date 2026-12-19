"""Gate 2: can a hand hold an upright 110 mm short carrier (body about 86 mm) and lift it 20 cm; which attitudes."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def att(pitch_deg, yaw_deg, closing):
    p, y = math.radians(pitch_deg), math.radians(yaw_deg)
    a = (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), -math.sin(p))
    return F.frame(a, closing)

cands = {
  "+x level, close y":      att(0, 0, (0, 1, 0)),
  "+x level, close -y":     att(0, 0, (0, -1, 0)),
  "+x 20 down, close y":    att(20, 0, (0, 1, 0)),
  "+x 20 down, close -y":   att(20, 0, (0, -1, 0)),
  "+x 40 down, close -y":   att(40, 0, (0, -1, 0)),
  "yaw -45 level, close h": att(0, -45, (1, 1, 0)),
  "yaw +45 level, close h": att(0, 45, (1, -1, 0)),
  "-y level, close x":      att(0, -90, (1, 0, 0)),
  "-y level, close -x":     att(0, -90, (-1, 0, 0)),
  "+y level, close x":      att(0, 90, (1, 0, 0)),
  "+y level, close -x":     att(0, 90, (-1, 0, 0)),
}
for arm in ("left", "right"):
    print(f"\n{arm} arm: z range (cm) with joint room >= 0.10, at (x, y) cm")
    pts = [(25, 0), (32, 0), (38, 0), (32, 10 if arm == "left" else -10), (38, 10 if arm == "left" else -10), (44, 0)]
    print("   attitude                 " + "  ".join(f"({x},{y})".rjust(11) for x, y in pts))
    for name, R in cands.items():
        row = []
        for x, y in pts:
            zs = [z for z in range(6, 60, 2) if F.ok(F.reach(arm, (x / 100, y / 100, z / 100), R), 0.10)]
            row.append(f"{zs[0]}-{zs[-1]}" if zs else "-")
        if any(r != "-" for r in row):
            print(f"   {name:24s} " + "  ".join(r.rjust(11) for r in row))
