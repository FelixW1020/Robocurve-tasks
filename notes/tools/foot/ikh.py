"""IK helpers for the offline checks."""
import math, sys
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F
from yam_arena import ik
from yam_arena.constants import READY


def frame(approach, closing):
    z = np.asarray(approach, float) / np.linalg.norm(approach)
    x = np.asarray(closing, float); x = x - z * (x @ z); x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])


_rng = np.random.default_rng(1)
seeds = [np.array(READY, float)] + [np.clip(np.array(READY) + _rng.normal(0, 0.6, 6), ik.LOWER, ik.UPPER) for _ in range(5)]


def best(arm, p, R, ss=None):
    b = None
    for s in (ss or seeds):
        q, pe, re = F.solve(arm, p, R, s, iters=250)
        if b is None or pe + 3 * re < b[1] + 3 * b[2]:
            b = (q, pe, re)
    return b
