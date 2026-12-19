"""Where can the left hand wait so that its wrist camera points at the send tube's mouth."""
import sys, math, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
mouth = np.array([0.41, -0.08, 0.30])
out = []
for x, y, z, dz in itertools.product((0.12, 0.18, 0.24), (0.06, 0.14, 0.22), (0.12, 0.18, 0.24, 0.30), (0.0, 0.04)):
    pos = np.array([x, y, z]); aim = mouth + (0, 0, dz) - pos
    for flip in (1, -1):
        R = F.frame(aim, (flip * aim[1], -flip * aim[0], 0.0))
        r = F.reach("left", pos, R)
        if F.ok(r, 0.12):
            out.append((round(r[2], 2), x, y, z, dz, flip, round(math.degrees(math.atan2(aim[2], math.hypot(aim[0], aim[1]))), 1)))
for o in sorted(out, reverse=True)[:14]:
    print("room %.2f  from (%.2f, %.2f, %.2f) aim +%.2f flip %d  elevation %.1f deg" % o)
