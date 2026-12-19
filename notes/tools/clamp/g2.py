"""Gate 1b (fast): roll range of key hand poses; stops at the first good seed."""
import sys, math
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def good(arm, p, R, room=0.03):
    for s in F.SEEDS:
        q, pe, re = F.solve(arm, p, R, s, iters=80)
        if pe < 1.0 and re < 1.0 and float(np.minimum(q - F.LOWER, F.UPPER - q).min()) >= room:
            return q
    return None

def rolls(arm, p, approach, closing0, step=30):
    a = np.asarray(approach, float); a /= np.linalg.norm(a)
    c0 = np.asarray(closing0, float); c0 = c0 - a * (c0 @ a); c0 /= np.linalg.norm(c0)
    out = ""
    for deg in range(-180, 180, step):
        t = math.radians(deg)
        c = c0 * math.cos(t) + np.cross(a, c0) * math.sin(t)
        out += "#" if good(arm, p, F.frame(a, c)) is not None else "."
    return out

def show(tag, arm, p, approach, closing0):
    print(f"{tag:22s} {arm:5s} {str(tuple(round(v,2) for v in p)):22s} {rolls(arm, p, approach, closing0)}", flush=True)

print("roll about approach, -180..150 step 30 (0 = closing axis as given)", flush=True)
for p in [(0.30, -0.06, 0.12), (0.30, -0.06, 0.18), (0.36, -0.06, 0.12), (0.36, 0.0, 0.16), (0.26, -0.10, 0.14)]:
    show("R level fwd (+x), z-close", "right", p, (1, 0, 0), (0, 0, 1))
for p in [(0.30, -0.10, 0.12), (0.30, -0.02, 0.16), (0.36, -0.06, 0.14)]:
    show("R level left (+y)", "right", p, (0, 1, 0), (0, 0, 1))
for lean in (30, 60):
    t = math.radians(lean)
    for p in [(0.30, -0.06, 0.12), (0.34, -0.04, 0.16)]:
        show(f"R lean fwd {lean}", "right", p, (math.sin(t), 0, -math.cos(t)), (0, 1, 0))
        show(f"R lean left {lean}", "right", p, (0, math.sin(t), -math.cos(t)), (1, 0, 0))
for p in [(0.30, -0.06, 0.10), (0.30, -0.06, 0.16), (0.30, 0.0, 0.16), (0.36, -0.04, 0.16), (0.36, 0.04, 0.14), (0.40, 0.0, 0.14), (0.32, -0.04, 0.22)]:
    show("R down", "right", p, (0, 0, -1), (1, 0, 0))
for p in [(0.30, 0.06, 0.10), (0.30, 0.06, 0.16), (0.30, 0.0, 0.16), (0.36, 0.04, 0.16), (0.32, 0.04, 0.22), (0.30, 0.10, 0.20)]:
    show("L down", "left", p, (0, 0, -1), (1, 0, 0))
for p in [(0.30, 0.06, 0.12), (0.30, 0.02, 0.16)]:
    show("L level right (-y)", "left", p, (0, -1, 0), (0, 0, 1))
    show("L level fwd (+x)", "left", p, (1, 0, 0), (0, 0, 1))
