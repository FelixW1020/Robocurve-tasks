"""On the station table stands a life-size training head on its neck, facing the robot. In front of it, on a length of
board, lies an adult nasal cannula: the nosepiece with its two prongs in the middle, the two head tubes running out
to either side over the board's ends and back to the junction they meet in, and the slide ring on both tubes just
above the junction.

The job: put the cannula on the manikin. Prongs in the nostrils, one tube over and behind each ear, and the slide
ring drawn up under the chin, snug but not tight. Then let go.

``CANN_RIG=probe`` leaves the slide ring out (a test rig for the first two steps).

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

import cannkit as K  # noqa: E402
from cannkit import Lariat, Solid, on_reset, on_step  # noqa: E402
from yam_arena.task_file import TABLE_TOP  # noqa: E402

SCENE = "station"
SCORE_OVER = "end"
TOP = TABLE_TOP[SCENE]

INSTRUCTION = "Put the nasal cannula on the manikin: prongs in the nostrils, tubing over both ears, and the slider up under the chin."

# -- layout (m; x away from the robot, y left, heights above the table) ---------------------------------------------------
RIG = os.environ.get("CANN_RIG", "full")
HEAD_AT = np.array((0.345, 0.000))                       # the head's axis
BOARD = (0.184, 0.400, 0.038)                            # a 40 cm length of 2x8 lumber, lying across in front of the head
BOARD_AT = np.array((0.153, 0.000))
NOSE_AT = np.array((0.220, 0.000))                       # the nosepiece's middle
NOSE_Z = BOARD[2] + K.BAR[2] / 2 + 0.0005
PINCH_Y = 0.218                                          # where each hand takes its tube: 1.8 cm past the board's end
TUBE_Z = BOARD[2] + K.R_TUBE                             # the tubes' middle where they lie on the board

HEAD, BOARD_N, CANNULA, SLIDER = "head", "board", "cannula", "slider"
TRACE = (CANNULA,) if RIG == "probe" else (CANNULA, SLIDER)

# -- scoring -----------------------------------------------------------------------------------------------------------
DEPTH = 0.004                     # a prong is in when its tip is this far up inside the nostril
UP_MAX = 45.0                     # ... and the prongs point up into the nose, within this of straight up
SLACK = (0.012, 0.036)            # the slide ring's top this far below the chin's underside: room for two fingers laid flat, and no more than three
RING_HALF = K.SLIDER[2] / 2
MIDLINE = 0.025                   # ... within this of the head's midline
CHIN_X = (-0.110, -0.030)         # ... and between the chin's point and the neck (head frame)
CLEAR = 0.030                     # both grippers this far from the nosepiece, the tubes and the slide ring
STILL = 0.020                     # m/s: every part of the cannula at rest
FLOOR = 0.050                     # a part this far below the table's top has fallen off it

_SEEN: dict = {"hands": None, "void": ""}


def head_pos() -> np.ndarray:
    return np.array([HEAD_AT[0], HEAD_AT[1], TOP])


DROP = -0.002                                            # the tubes rise 2 mm toward the junction, so the slide ring clears the board


def _objects() -> list:
    turn = (0.0, 0.0, math.sin(math.pi / 4), math.cos(math.pi / 4))        # the nosepiece's line across, its prongs toward the head
    nose = np.array([NOSE_AT[0], NOSE_AT[1], TOP + NOSE_Z])
    out = [Solid(HEAD, pos=tuple(head_pos()), size=(0.19, 0.19, K.CROWN), kind="head"),
           Solid(BOARD_N, pos=(BOARD_AT[0], BOARD_AT[1], TOP), size=BOARD, kind="board"),
           Lariat(CANNULA, pos=tuple(nose), size=(0.48, 0.16, 0.01), quat=turn, drop=DROP)]
    if RIG != "probe":
        at, rot = K.lariat_layout(DROP)["slider"]
        r0 = K.rotation(turn)
        out.append(Solid(SLIDER, pos=tuple(nose + r0 @ at), size=K.SLIDER, kind="slider", quat=K.quat_of(r0 @ rot)))
    return out


OBJECTS = _objects()
K._SPECS.clear()


def _clearance(obj) -> float:
    """The least distance (m) from either gripper's grasp point to the nosepiece, a tube link or the slide ring."""
    hands = _SEEN["hands"]
    if not hands:
        return 1.0
    c = obj[CANNULA]
    pts = np.vstack([c.pos[None], c.left, c.right] + ([obj[SLIDER].pos[None]] if SLIDER in obj else []))
    return float(min(np.linalg.norm(pts - np.asarray(h["tool"], float), axis=1).min() for h in hands.values()))


def measure(obj) -> dict:
    c, hp = obj[CANNULA], head_pos()
    fit = K.prong_fit(c.pos, c.quat_xyzw, hp)
    prongs = all(fit["in"]) and min(fit["depth"]) >= DEPTH and fit["up_deg"] <= UP_MAX
    ears = [K.ear_fit(c.left, hp, 1.0), K.ear_fit(c.right, hp, -1.0)]
    out = {"prongs": bool(prongs), "fit": fit, "ears": [bool(e["on"]) for e in ears], "ear_links": [(e["over"], e["behind"]) for e in ears],
           "clear": _clearance(obj), "speed": float(c.speed), "fallen": bool(c.low[2] < TOP - FLOOR), "slider": False, "below_chin": None, "tight": False}
    if SLIDER in obj:
        q = K.in_head(obj[SLIDER].pos, hp)
        gap = K.CHIN_Z - q[2] - RING_HALF                              # from the chin's underside down to the ring's top
        out["below_chin"] = float(gap)
        under = abs(q[1]) <= MIDLINE and CHIN_X[0] <= q[0] <= CHIN_X[1]
        out["slider"] = bool(SLACK[0] <= gap <= SLACK[1] and under)
        out["tight"] = bool(gap < SLACK[0] and under)                   # drawn up too far: less than two fingers' room
        out["speed"] = max(out["speed"], float(np.linalg.norm(obj[SLIDER].lin_vel)))
    return out


def score_from(prongs: bool, ears: int, slider: bool, released: bool, still: bool, void: bool) -> float:
    """0 if void (the cannula has fallen off the table, or the slide ring is drawn up tight under the chin) or the
    prongs are not in both nostrils. 0.25 prongs in. 0.5 and one tube over and behind an ear.
    0.75 and both. 1.0 and the slide ring under the chin, both grippers clear and everything at rest."""
    if void or not prongs:
        return 0.0
    if ears == 0:
        return 0.25
    if ears == 1:
        return 0.5
    if slider and released and still:
        return 1.0
    return 0.75


@on_reset
def _reset(environment) -> None:
    _SEEN["hands"], _SEEN["void"] = None, ""


@on_step
def _watch(environment) -> None:
    _SEEN["hands"] = K.hand_points(environment)


def score(objects) -> float:
    m = measure(objects)
    return score_from(m["prongs"], sum(m["ears"]), m["slider"], m["clear"] >= CLEAR, m["speed"] <= STILL, m["fallen"] or m["tight"] or bool(_SEEN["void"]))


def success(objects) -> bool:
    return score(objects) >= 1.0


def report(objects) -> dict:
    m = measure(objects)
    f = m["fit"]
    return {"prongs": m["prongs"], "in": f["in"], "depth_mm": [round(1000 * d, 1) for d in f["depth"]], "up_deg": round(f["up_deg"], 1),
            "ears": m["ears"], "ear_links": m["ear_links"], "slider": m["slider"], "tight": m["tight"],
            "below_chin_mm": None if m["below_chin"] is None else round(1000 * m["below_chin"], 1),
            "clear_mm": round(1000 * m["clear"], 1), "speed_mm_s": round(1000 * m["speed"], 1), "void": _SEEN["void"]}


def demo(objects=None, seed=None):
    return {}
