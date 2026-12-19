"""box22 gate: reach of the key fingertip poses for folding a 10 in pizza box whose base (254 mm square) sits on a 45 mm
block, front toward the robot, side walls left and right, lid away. Positions: x away from the robot, y left, z above the
table. Usage: PYTHONPATH=<yampkg> python gate1.py"""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
H, W, B, T = 0.044, 0.254, 0.045, 0.003          # wall height, base side, block height, board
def show(name, arm, pts, appr, closings=((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0))):
    out = []
    for p in pts:
        best = None
        for cl in closings:
            r = F.reach(arm, np.array(p, float), F.frame(appr, cl))
            good = F.ok(r, 0.05)
            if best is None or (good, r[2]) > (best[0], best[1]): best = (good, r[2], r[0], r[1])
        out.append(("ok%.2f" % best[1]) if best[0] else ("NO(%.0fmm,%.0fdeg)" % (best[2], best[3])))
    print(f"  {name:46s} {arm:5s} {out}")
for lot, cx, cy in (("A", 0.36, 0.0), ("B", 0.375, 0.015)):
    print(f"== layout {lot}: base centre ({cx}, {cy}); front crease x {cx-W/2:.3f}, back crease x {cx+W/2:.3f}")
    zb = B + T
    for lean in (30, 45, 60):
        s, c = math.sin(math.radians(lean)), math.cos(math.radians(lean))
        # side walls: tip pointing inward and down, from under the outer edge up to the wall's outer face
        for arm, sg in (("left", 1), ("right", -1)):
            pts = [(cx + dx, cy + sg * (W / 2 + H + 0.004), zb - 0.008) for dx in (-0.08, 0.0, 0.08)] + \
                  [(cx + dx, cy + sg * (W / 2 + 0.03), zb + 0.03) for dx in (0.0,)] + [(cx, cy + sg * (W / 2 + 0.008), zb + 0.030)]
            show(f"side wall, lean {lean} tip inward", arm, pts, (0, -sg * s, -c))
        # front wall: tip pointing away and down, from under its outer part up to its outer face
        for arm in ("right", "left"):
            pts = [(cx - W / 2 - 0.035, cy + dy, zb - 0.008) for dy in (-0.06, 0.0, 0.06)] + [(cx - W / 2 - 0.008, cy, zb + 0.03)]
            show(f"front wall lift, lean {lean} forward", arm, pts, (s, 0, -c))
        # lid: tip under the lid 6 cm beyond the back wall, then up and back over the box
        for arm in ("right", "left"):
            pts = [(cx + W / 2 + H + 0.06, cy, zb - 0.008), (cx + W / 2 + H + 0.03, cy, zb + 0.08), (cx + W / 2, cy, zb + H + 0.12), (cx + W / 2 - 0.06, cy, zb + H + 0.10)]
            show(f"lid flip, lean {lean} forward", arm, pts, (s, 0, -c))
    # straight-down pushes: tabs, roll-over, flap tucks
    for arm, sg in (("left", 1), ("right", -1)):
        show("tab sweep (down)", arm, [(cx - W / 2 - 0.045, cy + sg * y, zb + 0.022) for y in (0.14, 0.11, 0.08)], (0, 0, -1))
        show("roll-over push (down), top to seated", arm, [(cx - W / 2 + dx, cy + sg * 0.04, zb + dz) for dx, dz in ((-0.01, 0.105), (0.03, 0.07), (0.012, 0.02))], (0, 0, -1))
        show("side flap tuck (down)", arm, [(cx + dx, cy + sg * (W / 2 - 0.006), zb + H + 0.01) for dx in (-0.08, 0.0, 0.08)], (0, 0, -1))
        show("front flap tuck / lid press (down)", arm, [(cx - W / 2 + 0.006, cy + sg * 0.03, zb + H + 0.01), (cx, cy + sg * 0.03, zb + H + 0.012)], (0, 0, -1))
        show("base hold-down near the back (down)", arm, [(cx + 0.08, cy + sg * 0.05, zb + 0.004)], (0, 0, -1))
