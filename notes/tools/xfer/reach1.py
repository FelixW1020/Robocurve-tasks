import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as A

def front(arm, q, tcp):
    pts = A.arm_points(arm, q, grip=0.13, skip=("link1", "link2"))
    return {n: float(v[:, 0].max() - tcp[0]) for n, v in pts.items()}

if __name__ == "__main__":
    arm = sys.argv[1] if len(sys.argv) > 1 else "right"
    for L in (10, 30, 55):
        ap = (math.sin(math.radians(L)), 0, -math.cos(math.radians(L)))
        for cl in ((0, 1, 0), (0, -1, 0)):
            R = F.frame(ap, cl)
            print(f"--- {arm} lean {L} closing {cl}")
            for z in (0.012, 0.07, 0.11, 0.13, 0.15, 0.17):
                row = []
                for x in (0.16, 0.22, 0.28, 0.34):
                    cells = []
                    for y in (-0.50, -0.40, -0.30, -0.20, -0.10, 0.0, 0.10):
                        r = F.reach(arm, (x, y if arm == "right" else -y, z), R)
                        if F.ok(r, room=0.05):
                            f = front(arm, r[3], np.array([x, y, z + F.TOP]))
                            cells.append("%+.0f" % (100 * max(f.values())))
                        else:
                            cells.append(" . ")
                    row.append(" ".join(c.rjust(3) for c in cells))
                print(f"z{z:.3f} | " + " | ".join(row))
