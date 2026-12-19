import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/case23")
from gate1 import *   # noqa
bx = 0.328
for H in (0.04, 0.06, 0.08, 0.10):
    for gam in (15, 25, 35):
        d = math.radians(gam); a = np.array([math.cos(d), 0, -math.sin(d)]); c = np.array([math.sin(d), 0, math.cos(d)])
        R = F.frame(a, c)
        top = np.array([bx + 0.002, 0, H + 0.0201])
        out = []
        for g, back in ((0.026, 0.07), (0.026, 0.0), (0.0155, 0.0)):
            r = F.reach("right", top - (g / 2) * c - 0.013 * a - back * a, R)
            for pin in (0.046,):
                for pl in (0, 15):
                    l = F.reach("left", tool((bx + pin, 0, H + 0.004), rot(pl)), rot(pl))
                    dd = G.closest(G.arm_points("right", r[3], g / 0.0939), G.arm_points("left", l[3], 0.72)) if F.ok(r) and F.ok(l) else (9, "", "")
                    out.append(f"{'ok' if F.ok(r) else 'NO'}{r[2]:.2f}/L{pl}{'ok' if F.ok(l) else 'NO'}{l[2]:.2f}/clr{1000*dd[0]:.0f}")
        print(f"lift {1000*H:.0f} mm, hand {gam} down:", " | ".join(out))
