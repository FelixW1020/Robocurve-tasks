"""Which bar places can the right arm serve, including the straight retreat from under the plate?"""
import math, sys
import numpy as np
from gate import *
arm = "right"
BAR_TOP = 0.160
for BX in (0.30, 0.33):
    for by in (-0.15, -0.14, -0.10, 0.0, 0.08, 0.11, 0.14):
        z_over = BAR_TOP + 0.015 + GRIP; z_seat = BAR_TOP - 0.052 + GRIP
        q, _ = solve(arm, (BX, by, z_over), 85)
        ok = []
        for tag, pos in (("over", (BX, by, z_over)), ("seat", (BX, by, z_seat)), ("back5", (BX - 0.05, by, z_seat - 0.004)), ("back9", (BX - 0.09, by, z_seat - 0.008)), ("up", (BX - 0.09, by, 0.22))):
            q2, _ = solve(arm, pos, 85, q)
            if q2 is None:
                ok.append(f"{tag} NO"); continue
            q = q2
            room = math.degrees(np.minimum(np.asarray(q) - F.LOWER, F.UPPER - np.asarray(q)).min())
            ok.append(f"{tag} {room:4.1f}")
        print(f"bar x {BX:.2f} y {by:+.2f}: " + " | ".join(ok), flush=True)
