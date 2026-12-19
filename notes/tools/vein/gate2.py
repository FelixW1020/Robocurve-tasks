import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/foot")
import fastik as F
from ikh import frame, best, seeds
from yam_arena import ik
import armgeo as G
X = 0.25
room = lambda q: float(np.minimum(q - ik.LOWER, ik.UPPER - q).min())
def run(needle_arm, ysite, zs, sgn):
    """sgn +1: needle points +y (shoulder on +y side); -1: needle points -y."""
    anchor_arm = "right" if needle_arm == "left" else "left"
    print(f"== needle {needle_arm}, points {'+y' if sgn>0 else '-y'}, site y {ysite}")
    for th in (10, 20, 30):
        t = math.radians(th)
        n = np.array([0, sgn * math.cos(t), -math.sin(t)])
        zt = np.array([0, -sgn * math.sin(t), -math.cos(t)])
        for cl in ((1, 0, 0), (-1, 0, 0)):
            R = frame(zt, cl)
            E = np.array([X, ysite, zs]); qL = None; row = []; okall = True
            for ins in (-0.04, 0.0, 0.012):
                g = E + n * ins - n * (0.0254 + 0.010 + 0.030)
                q, pe, re = best(needle_arm, g, R, ([qL] if qL is not None else []) + seeds); qL = q
                okk = pe < 2 and re < 1.5; okall &= okk
                row.append(f"{ins*1000:+.0f}:{'ok' if okk else 'NO'}/{room(q):.2f}")
            if not okall:
                print(f" th{th} cl{cl[0]:+d}: " + " ".join(row)); continue
            for yd in (0.08, 0.10, 0.12, 0.14):
                for ca in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
                    Ra = frame((0, 0, -1), ca)
                    pa = np.array([X, ysite - sgn * yd, zs - 0.03 + 0.009])
                    qa, pe, re = best(anchor_arm, pa, Ra, seeds)
                    if pe < 2 and re < 1.5:
                        d = G.closest(G.arm_points(needle_arm, qL, grip=0.2), G.arm_points(anchor_arm, qa, grip=0.0))
                        row.append(f"a{yd*100:.0f}{'x' if ca[0] else 'y'}{'+' if sum(ca)>0 else '-'}:{room(qa):.2f}/gap{d[0]*100:.1f}")
            print(f" th{th} cl{cl[0]:+d}: " + " ".join(row))
run("left", 0.06, 0.10, +1)
run("right", -0.06, 0.10, -1)
run("left", 0.00, 0.10, +1)
