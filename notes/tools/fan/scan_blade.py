"""Where the blade's towel can lie so that the left hand can take the blade by one blade (coming down its slope) and
carry it to the shaft: IK for the lead-in, the hold, the lift and the carry."""
import os, sys, math
import numpy as np
TASK = "/Users/felixwang1020/wt-fan/tasks/put-a-table-fan-back-together"
sys.path.insert(0, TASK)
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools"); sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F, armgeo as G
from yam_arena import task_file
os.environ["FAN_LOT"] = "A"
T = task_file.load(TASK + "/task.py").module
import demo as D
K = T.K

ARM = sys.argv[1] if len(sys.argv) > 1 else "left"
YS = (0.20, 0.25, 0.30, 0.35, 0.40, 0.45) if ARM == "left" else (-0.50, -0.45, -0.40, -0.35, -0.30)

def ok(p, R):
    r = F.reach(ARM, (p[0], p[1], p[2] - T.TOP), R)
    return F.ok(r, 0.05)

if __name__ == "__main__":
    pl = D.plan(T)
    b = pl["blade"]
    turn = K._rz(math.radians(b["yaw0"]))
    fan = pl["fan"]
    top = b["over"] + turn @ b["hold"]
    seat = b["seat"] + turn @ b["hold"]
    for rot_i, rot in enumerate(b["grip_rot"]):
        r0 = turn @ rot
        print("grip", rot_i, "at the fan: over", ok(top, r0), "seat", ok(seat, r0))
        for bx in (0.26, 0.30, 0.34, 0.38, 0.42, 0.46, 0.50):
            row = []
            for by in YS:
                c = np.array([bx, by, b["start"][2]])
                at0 = c + turn @ b["hold"]
                up0 = np.array([at0[0], at0[1], top[2]])
                checks = [ok(at0 - D.LEAD * r0[:, 2], r0), ok(at0, r0), ok(up0, r0)]
                # the carry: straight line from up0 to top, 6 points
                carry = all(ok(up0 + f * (top - up0), r0) for f in (0.2, 0.4, 0.6, 0.8))
                row.append("".join("Y" if v else "n" for v in checks) + ("C" if carry else "-"))
            print("  blade x %.2f:" % bx, "  ".join("y%.2f %s" % (by, r) for by, r in zip(YS, row)), flush=True)
