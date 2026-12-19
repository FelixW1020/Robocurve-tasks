"""On the station table: a section of concrete walk (two patio stones side by side), a strip of turf beside it, and
a hand scoop of coarse rock salt lying on two stacked bricks in front of it.

The walk has been shovelled and is still icy. The job is to salt it the way winter-maintenance guides ask: a thin,
even scatter with space between the grains, over the whole walk, no piles, and none on the grass. The scoop holds
nearly twice what this section needs, so emptying it is wrong; what is left stays in the scoop, which goes back on
the bricks. The walk is wider than one arm can cover, so each hand salts the stone on its own side and the scoop
changes hands on the bricks.

Where the walk, the turf and the bricks stand changes with ``SALT_LOT`` (A or B).

Run it:    inspect-robots run --embodiment yam_arena -E task=task.py -E object_jitter=0 --scorer task_score ...
Demo:      python demo.py task.py out_dir
"""

from __future__ import annotations

import math
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import saltkit as K  # noqa: E402
from saltkit import Grain, Scoop, on_reset, on_step  # noqa: E402
from yam_arena.task_file import TABLE_TOP, Box  # noqa: E402

SCENE = "station"
SCORE_OVER = "end"
TOP = TABLE_TOP[SCENE]

INSTRUCTION = ("This walk has been shovelled but is still icy. Salt it with the scoop: a thin, even scatter over the "
               "whole walk, about a grain every three inches, no piles and nothing on the grass. Then put the scoop "
               "back on the bricks with what is left in it.")

# -- layout (m; x away from the robot, y left, heights above the table) ---------------------------------------------------
LOT = os.environ.get("SALT_LOT", "A")
# walk: its near edge (x) and its middle (y). turf: which side of the walk the grass is on.
LAYOUT = {
    "A": {"walk": (0.315, 0.000), "turf": "far"},
    "B": {"walk": (0.325, 0.020), "turf": "right"},
}[LOT]
X0, Y0 = LAYOUT["walk"]
TURF_SIDE = LAYOUT["turf"]
STONE = 0.406                      # a nominal 16 x 16 in patio stone (an estimate: makers' sizes are a little under)
STONE_T = 0.045                    # its thickness (an estimate; stones sold as 2 in are 1 5/8 to 1 7/8 in)
TURF_W, TURF_T = 0.120, 0.012      # the strip of artificial turf: width, pile height (estimates)
BRICK = (0.092, 0.194, 0.114)      # two modular bricks stacked flat, each 3 5/8 x 7 5/8 x 2 1/4 in (nominal sizes)
REST_GAP = 0.003                   # the bricks stand this far in front of the walk
COUNT = 80                         # grains in the scoop at the start (11 g)
GAP = 0.0004                       # loose parts start this far above what they rest on

STONES = ("stone_left", "stone_right")
TURF = "turf"
REST = "bricks"
SCOOP = "scoop"
GRAINS = tuple(f"grain_{k:02d}" for k in range(COUNT))

REST_XY = (X0 - REST_GAP - BRICK[0] / 2, Y0)
GRIP_XY = (X0 - 0.100, Y0)         # the middle of the scoop's handle at the start, which overhangs the bricks
SCOOP_Z = BRICK[2] + K.AXIS_UP     # ... and its height above the table

# -- scoring -----------------------------------------------------------------------------------------------------------
CELL = STONE / 2                   # the walk is scored in eight squares, four to a stone
CELL_MIN, CELL_MAX = 2, 10         # grains a square must hold, and may hold
CAP = 46                           # grains on the whole walk: 6.4 g, "no more than 4 lbs. of salt per 1,000 square feet"
PILE = 20                          # more than this in one square is a pile, and voids the trial
OVER = 69                          # more than this on the whole walk (one and a half times the cap) voids the trial
OFF_MAX = 20                       # more than this off the walk (turf, table, bricks) voids the trial
TURF_MAX = 2                       # grains allowed on the turf
STRAY_MAX = 3                      # grains allowed anywhere else off the walk and out of the scoop
BACK_XY, BACK_UP, BACK_TILT = 0.030, 0.005, 10.0   # the scoop is back: this near its place, this low, this level (deg)
CLEAR = 0.030                      # both grippers this far from the scoop
STILL, GRAIN_STILL = 0.02, 0.05    # m/s: the scoop, and every grain
HOLD = 20                          # control steps (1 s) the full-score state has to last before the trial ends


def turf_box() -> tuple:
    """The turf strip's centre (x, y) and size (x, y)."""
    if TURF_SIDE == "far":
        return (X0 + STONE + TURF_W / 2, Y0), (TURF_W, 2 * STONE)
    return (X0 + STONE / 2, Y0 - STONE - TURF_W / 2), (STONE, TURF_W)


def scoop_start() -> tuple:
    return np.array([GRIP_XY[0], GRIP_XY[1], TOP + SCOOP_Z + GAP]), (0.0, 0.0, 0.0, 1.0)


def grain_start(k: int) -> np.ndarray:
    pos, quat = scoop_start()
    return K.place(pos, quat, K.grain_grid(COUNT)[k])


def _objects() -> list:
    tup = lambda v: tuple(float(x) for x in v)   # noqa: E731
    concrete, green, red = (0.62, 0.62, 0.60), (0.22, 0.45, 0.20), (0.55, 0.25, 0.18)
    objs = [Box(name, pos=(X0 + STONE / 2, Y0 + s * STONE / 2, TOP + STONE_T / 2), size=(STONE - 0.002, STONE - 0.002, STONE_T),
                color=concrete) for name, s in zip(STONES, (1.0, -1.0))]
    (tx, ty), (tw, tl) = turf_box()
    objs.append(Box(TURF, pos=(tx, ty, TOP + TURF_T / 2), size=(tw, tl, TURF_T), color=green))
    objs.append(Box(REST, pos=(REST_XY[0], REST_XY[1], TOP + BRICK[2] / 2), size=BRICK, color=red))
    pos, quat = scoop_start()
    objs.append(Scoop(SCOOP, pos=tup(pos), quat=quat, size=(K.S_LEN, K.BOWL_W, K.S_H), mass=K.S_MASS))
    for k, name in enumerate(GRAINS):
        objs.append(Grain(name, pos=tup(grain_start(k)), size=(K.GRAIN,) * 3, mass=K.GRAIN_MASS))
    return objs


OBJECTS = _objects()


# -- where a grain is ------------------------------------------------------------------------------------------------
def cell_of(p) -> int | None:
    """Which of the walk's eight squares a point is over (0 to 7), or None if it is not on the walk. Squares are
    numbered from the robot's right to its left, near row first: 0 to 3 near, 4 to 7 far."""
    x, y, z = float(p[0]), float(p[1]), float(p[2]) - TOP
    if not (X0 <= x <= X0 + STONE and Y0 - STONE <= y <= Y0 + STONE and z <= STONE_T + 0.012):
        return None
    ix = min(1, int((x - X0) / CELL))
    iy = min(3, int((y - (Y0 - STONE)) / CELL))
    return 4 * ix + iy


def on_turf(p) -> bool:
    (tx, ty), (tw, tl) = turf_box()
    return bool(abs(p[0] - tx) <= tw / 2 and abs(p[1] - ty) <= tl / 2 and p[2] - TOP <= TURF_T + 0.012)


def tally(grains, scoop_pos, scoop_quat) -> tuple:
    """Sort the grains by where their centres are: (grains in each of the eight squares, on the turf, in the scoop,
    anywhere else)."""
    cells, turf, held, stray = [0] * 8, 0, 0, 0
    for p in grains:
        c = cell_of(p)
        if K.in_scoop(p, scoop_pos, scoop_quat):
            held += 1
        elif c is not None:
            cells[c] += 1
        elif on_turf(p):
            turf += 1
        else:
            stray += 1
    return cells, turf, held, stray


def scoop_back(pos, quat, low: float, speed: float) -> bool:
    """The scoop is back on the bricks: the middle of its handle within 3 cm of where it started (seen from above),
    its underside within 5 mm of the bricks' top, within 10 degrees of level, and at rest."""
    tilt = math.degrees(math.acos(float(np.clip(K._rotation(quat)[2, 2], -1.0, 1.0))))
    near = math.hypot(float(pos[0]) - GRIP_XY[0], float(pos[1]) - GRIP_XY[1]) <= BACK_XY
    return bool(near and abs(low - BRICK[2]) <= BACK_UP and tilt <= BACK_TILT and speed < STILL)


def score_from(cells, turf: int, stray: int, back: bool, clear: bool, still: bool) -> float:
    """Pure scoring rule. ``cells``: grains in each of the walk's eight squares. ``turf``: grains on the turf.
    ``stray``: grains anywhere else that is neither the walk nor the scoop. ``back``: the scoop is back on the bricks.
    ``clear``: both grippers are 3 cm from it. ``still``: every grain is at rest.
    0 if any square holds more than 20 grains (a pile), the walk holds more than 69 in all (one and a half times
    the cap: the scoop emptied), or more than 20 grains lie off the walk. Otherwise 0 until at least four squares
    hold 2 grains; 0.25 from then; 0.5 when all eight hold at least 2; 0.75 when also none holds more than 10; 1.0
    when also the walk holds no more than 46 in all, the turf no more than 2, no more than 3 lie elsewhere, the scoop
    is back, the grippers are clear and everything is at rest."""
    if max(cells) > PILE or sum(cells) > OVER or turf + stray > OFF_MAX:
        return 0.0
    reached = sum(1 for c in cells if c >= CELL_MIN)
    if reached < 4:
        return 0.0
    if reached < 8:
        return 0.25
    if max(cells) > CELL_MAX:
        return 0.5
    done = sum(cells) <= CAP and turf <= TURF_MAX and stray <= STRAY_MAX and back and clear and still
    return 1.0 if done else 0.75


# -- what the trial looks like now ------------------------------------------------------------------------------------
_STATE: dict = {}


def _clear() -> None:
    _STATE.update(steps=0, cells=[0] * 8, turf=0, held=COUNT, stray=0, back=True, clear=True, still=True, near=0.0,
                  low=0.0, hold=0, score=0.0, scoop=[0.0] * 5)


_clear()


@on_reset
def _reset(environment) -> None:
    _clear()


@on_step
def _watch(environment) -> None:
    from yam_arena.scene import object_states   # importable only once the simulator has started

    s = _STATE
    s["steps"] += 1
    st = object_states(environment, [SCOOP, *GRAINS])
    sc = st[SCOOP]
    cells, turf, held, stray = tally([st[g].pos for g in GRAINS], sc.pos, sc.quat_xyzw)
    hands = np.array([p for side in K.gripper_points(environment) for p in side])
    near = K.scoop_distance(hands, sc.pos, sc.quat_xyzw)
    low = float(sc.low[2] - TOP)
    back = scoop_back(sc.pos, sc.quat_xyzw, low, float(np.linalg.norm(sc.lin_vel)))
    fastest = max(float(np.linalg.norm(st[g].lin_vel)) for g in GRAINS)
    rot = K._rotation(sc.quat_xyzw)
    s.update(cells=cells, turf=turf, held=held, stray=stray, back=back, clear=bool(near >= CLEAR),
             still=bool(fastest < GRAIN_STILL), near=near, low=low,
             scoop=[round(1000 * float(v), 1) for v in sc.pos - [0.0, 0.0, TOP]]
             + [round(math.degrees(math.asin(float(np.clip(-rot[2, 0], -1.0, 1.0)))), 1),
                round(math.degrees(math.atan2(rot[1, 0], rot[0, 0])), 1)])
    s["score"] = score_from(cells, turf, stray, back, s["clear"], s["still"])
    s["hold"] = s["hold"] + 1 if s["score"] >= 1.0 else 0


# -- scoring --------------------------------------------------------------------------------------------------------
def score(objects) -> float:
    """Scored at the end of the trial, from where the grains and the scoop are then. The walk is eight 20 cm squares,
    four to a stone. A grain counts for the square its centre is over, for the turf if it is over the turf, for the
    scoop if it is inside the bowl, and as stray otherwise. 0 if any square holds more than 20 grains, the walk holds
    more than 69 in all, or more than 20 lie off the walk. Otherwise: 0.25 when at least four squares hold 2 or more; 0.5 when all eight do; 0.75 when
    also none holds more than 10; 1.0 when also the walk holds no more than 46 in all, the turf no more than 2 and no
    more than 3 lie elsewhere, the scoop is back on the bricks (handle within 3 cm of its place, level within 10
    degrees, resting), both grippers are at least 3 cm from it, and every grain is at rest."""
    return float(_STATE["score"])


def success(objects) -> bool:
    return _STATE["hold"] >= HOLD


def report(objects) -> dict:
    s = _STATE
    return {"score": score(objects), "lot": LOT, "cells": list(s["cells"]), "walk": int(sum(s["cells"])), "turf": s["turf"],
            "in_scoop": s["held"], "stray": s["stray"], "back": s["back"], "clear": s["clear"], "still": s["still"],
            "near_mm": round(1000 * float(s["near"]), 1), "low_mm": round(1000 * float(s["low"]), 1),
            "scoop_mm_pitch_yaw": list(s["scoop"])}


def demo(objects=None, seed=None):
    return {}
