"""Where can each hand, pointing straight down or leaning, put its closed fingertips on the table?
    python cards-reach1.py
For a grid of table points: least joint room (rad) of the best IK solution with the fingertip ends 5 mm up, or -- ."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
TIP = 0.013
def rot_for(lean_deg, toward, closing):
    a = math.radians(lean_deg)
    t = np.asarray(toward, float); t = t / (np.linalg.norm(t) or 1.0)
    return F.frame((t[0] * math.sin(a), t[1] * math.sin(a), -math.cos(a)), closing)
for arm in ("left", "right"):
    print(arm, "base", np.round(F.BASES[arm], 3))
    for lean, toward in ((0, (1, 0)), (20, (1, 0)), (35, (1, 0))):
        for closing in ((0, 1, 0), (1, 0, 0)):
            rot = rot_for(lean, toward, closing)
            print(f" lean {lean} fwd, closing {closing}")
            for x in (0.14, 0.20, 0.26, 0.32, 0.38, 0.44, 0.50):
                row = []
                for y in (-0.30, -0.22, -0.14, -0.06, 0.0, 0.06, 0.14, 0.22, 0.30):
                    tip = np.array([x, y, 0.005])
                    r = F.reach(arm, tip - TIP * rot[:, 2], rot)
                    row.append(f"{r[2]:5.2f} " if (r[0] < 1.0 and r[1] < 1.0) else "  --  ")
                print(f"  x {x:.2f}: " + "".join(row))
