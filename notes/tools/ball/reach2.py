"""Layout check: tray along x at y = Y_TRAY, drop spot D on the right, bin, with both hands' key poses and the two arms'
clearance at the catch."""
import math, sys, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
import fastik as F
import armgeo as A

R_BALL = 0.033
TOP = F.TOP

def lean_frame(phi, lean, flip=False):
    h = np.array([math.cos(phi), math.sin(phi), 0.0]); side = np.array([-math.sin(phi), math.cos(phi), 0.0])
    a = math.radians(lean)
    return F.frame(-np.array([0, 0, 1.0]) * math.cos(a) + h * math.sin(a), -side if flip else side)

def best(arm, p, R):
    r = F.reach(arm, p, R)
    return r  # pe, re, room, q

def show(tag, arm, p, R):
    cands = []
    for Rr in (R, R @ np.diag([-1.0, -1.0, 1.0])):          # the same hold with the hand turned half a turn about its approach
        pe, re, room, q = best(arm, p, Rr)
        cands.append(((not (pe < 1.0 and re < 1.0), -room), pe, re, room, q))
    _, pe, re, room, q = min(cands, key=lambda c: c[0])
    okk = pe < 1.0 and re < 1.0 and room > 0.03
    print(f"{tag:34s} {arm:5s} p=({p[0]:.3f},{p[1]:+.3f},{p[2]:.3f}) {'ok ' if okk else 'NO '} room {math.degrees(room):5.1f} deg  q={np.round(q,2)}")
    return q if okk else None

cfg = dict(tray_x=float(sys.argv[6]) if len(sys.argv) > 6 else 0.27, tray_y=float(sys.argv[1]) if len(sys.argv) > 1 else 0.02, D=(0.30, -0.17), bin=(0.20, -0.36))
if len(sys.argv) > 3:
    cfg["D"] = (float(sys.argv[2]), float(sys.argv[3]))
if len(sys.argv) > 5:
    cfg["bin"] = (float(sys.argv[4]), float(sys.argv[5]))
print(cfg)
slots = [(cfg["tray_x"] + (k - 1.5) * 0.076, cfg["tray_y"]) for k in range(4)]
zc = 0.006 + R_BALL                      # ball centre in the tray
# right hand picks each ball: top-down, closing along y
for k, (x, y) in enumerate(slots):
    show(f"R pick slot {k} top-down", "right", (x, y, zc), lean_frame(0.0, 0.0))
    show(f"R pick slot {k} lean 30", "right", (x, y, zc), lean_frame(0.0, 30.0))
    show(f"L place slot {k} top-down", "left", (x, y, zc + 0.01), lean_frame(0.0, 0.0))
    show(f"L place slot {k} lean 30 from left", "left", (x, y, zc + 0.01), lean_frame(math.radians(-90), 30.0))
D = cfg["D"]
H = 0.35                                  # drop height of the ball's bottom
zr = H + R_BALL
qr = None
for lean, phi in ((66, 0), (55, 0), (66, 30), (55, 30), (40, 0)):
    q = show(f"R drop lean {lean} heading {phi}", "right", (D[0], D[1], zr), lean_frame(math.radians(phi), lean))
    if q is not None and qr is None:
        qr = (q, lean, phi)
good_apex = 0.555 * H + R_BALL
ql = None
for phi in (-90, -60, -120):
    for flip in (False, True):
        q = show(f"L ring heading {phi} flip {int(flip)}", "left", (D[0], D[1], good_apex), lean_frame(math.radians(phi), 90.0, flip))
        if q is not None and ql is None:
            ql = (q, phi, flip)
if qr and ql:
    d = A.closest(A.arm_points("right", qr[0], 0.7), A.arm_points("left", ql[0], 0.95))
    print("arms apart at the catch:", round(d[0] * 1000), "mm", d[1], d[2], "| R", qr[1:], "L", ql[1:])
# right hand picks a settled dead ball at D and bins it
show("R pick at D top-down", "right", (D[0], D[1], R_BALL), lean_frame(0.0, 0.0))
show("R pick at D top-down flip", "right", (D[0], D[1], R_BALL), lean_frame(0.0, 0.0, True))
show("R pick at D lean 30", "right", (D[0], D[1], R_BALL), lean_frame(0.0, 30.0))
b = cfg["bin"]
for lean in (0, 30):
    show(f"R over bin lean {lean}", "right", (b[0], b[1], 0.094 + 0.03 + R_BALL), lean_frame(0.0, float(lean)))
    show(f"R over bin lean {lean} flip", "right", (b[0], b[1], 0.094 + 0.03 + R_BALL), lean_frame(0.0, float(lean), True))
