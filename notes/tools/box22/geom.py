"""Offline geometry check of the folded box: every panel's extent in the box frame, and overlaps between panels."""
import sys, itertools
import numpy as np
sys.path.insert(0, "."); import boxkit as K
def ext(folds):
    P = K.fk(folds); out = {}
    for n in K.ORDER:
        bs = []
        for c, sz in K.BOXES[n]:
            h = np.array(sz) / 2
            pts = np.array([np.array(c) + h * np.array(s) for s in itertools.product((-1, 1), repeat=3)])
            w = K.panel_points(n, P[n], pts); bs.append((w.min(0), w.max(0)))
        out[n] = bs
    return out
full = {n: 90.0 for n in K.ORDER[1:]}
for label, folds in (("flat", {}), ("stage 1 locked", {**{n: 90.0 for n in ("wall_l", "wall_r", "tab_l", "tab_r", "front", "cap", "leaf")}}), ("closed", full)):
    X = ext(folds); print("==", label)
    if label != "flat":
        for n in K.ORDER:
            lo = np.min([b[0] for b in X[n]], 0); hi = np.max([b[1] for b in X[n]], 0)
            print(f"  {n:7s} x {1000*(lo[0]-K.XF):7.1f}..{1000*(hi[0]-K.XF):7.1f} (from front crease)  y {1000*lo[1]:7.1f}..{1000*hi[1]:7.1f}  z {1000*lo[2]:6.1f}..{1000*hi[2]:6.1f}")
    bad = []
    for a, b in itertools.combinations(K.ORDER, 2):
        if K.PANELS[a][0] == b or K.PANELS[b][0] == a: continue
        for (l1, h1) in X[a]:
            for (l2, h2) in X[b]:
                pen = np.minimum(h1, h2) - np.maximum(l1, l2)
                if (pen > 1e-5).all(): bad.append((a, b, [round(1000 * float(v), 2) for v in pen]))
    print("  overlaps (mm):", bad or "none")
print("masses g:", {n: round(1000 * m, 1) for n, m in K.masses().items()}, "total", round(1000 * sum(K.masses().values()), 1))
