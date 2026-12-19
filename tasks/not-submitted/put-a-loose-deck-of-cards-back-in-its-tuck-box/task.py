"""A deck of 52 playing cards lies on a narrow strip of board as a loose pile, as it is left after a game: every card a
few millimetres out of line with the others. Its cardboard tuck box lies on the table just beyond the strip's end, on
its back, open, its mouth toward the pile.

The job: get all 52 cards into the box, tuck the flap shut and let go.

Every card is its own loose body, 0.29 mm thick. Pushed carelessly the pile shears and fans; the box's mouth is
1.7 mm wider than a card, so every card that lies out of line has to be brought into line as it goes in; the empty box
weighs a few grams and slides away from a deck pushed into it unless a hand holds it; and the flap shuts only with its
two dust flaps folded in under it and its tongue tucked inside the front panel.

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

import tuckkit as K  # noqa: E402
from tuckkit import Board, Card, TuckBox, on_reset, on_step  # noqa: E402
from yam_arena.task_file import TABLE_TOP  # noqa: E402

SCENE = "station"
SCORE_OVER = "end"
TABLE = TABLE_TOP[SCENE]

INSTRUCTION = "Put this loose deck of cards back in its box, all 52 of them, and tuck the flap shut."

# -- layout (m; x away from the robot, y left, heights above the table) ---------------------------------------------------
LOT = os.environ.get("TUCK_LOT", "A")
STRIP = "strip"
BLOCK = "block"
BLOCK_T, BLOCK_W = 0.019, 0.038              # the box's block: a length of 1x2 lumber lying flat (19 x 38 mm)
STRIP_T, STRIP_W = BLOCK_T + 0.00635, 0.038  # the deck's strip: the same lumber with a 1/4 in strip on top (25.35 mm)
STRIP_X = (0.095, 0.300)                     # its near and far ends
TOP = TABLE + STRIP_T                        # the strip's top: the deck lies on it
PILE_XY = (0.215, 0.000)                     # the middle of the deck
BOX = "tuck_box"
BOX_XY = (0.328, 0.000)                      # the middle of the box's mouth (the flap's hinge line)
BLOCK_X = (BOX_XY[0] + 0.010, BOX_XY[0] + K.OUT_L + 0.019)   # the block: the box's mouth end overhangs it by 1 cm
COUNT = int(os.environ.get("TUCK_COUNT", "52"))   # cards in the deck (52; fewer only for solver probes)
GAP = 0.00002                                # each card starts this far above the one under it
SPREAD = eval(os.environ.get("TUCK_SPREAD", "(0.003, 0.0003, 0.15)"))   # the deck as it starts: each card up to this far out of
#                                              line along the deck (m) and across it (m), and turned up to this much (degrees)
ROUGH = float(os.environ.get("TUCK_ROUGH", "1.0"))
INBOX = False

CARDS = tuple(f"card_{k:02d}" for k in range(COUNT))       # card_00 is the bottom card


def _offsets() -> np.ndarray:
    """Each card's place in the rough pile: (along, across, turn in degrees) from the pile's middle. A fixed table
    (the same numbers every run), drawn once from a seeded generator."""
    rng = np.random.RandomState(52)
    return (rng.uniform(-1.0, 1.0, size=(52, 3)) * np.array(SPREAD) * ROUGH)[:COUNT]


OFFSETS = _offsets()

# -- scoring -----------------------------------------------------------------------------------------------------------
IN_TOL = 0.001           # a card is in the box when no corner of it is more than this outside the box's inside space
FLAT = 10.0              # degrees: a card lies flat within this of level
HALF = 26                # cards in the box for a quarter
ALMOST = 50              # cards in the box for half marks
SHUT = 80.0              # degrees: the closing flap stands across the mouth within 10 degrees of square
TUCK = 0.005             # the tongue's free edge is at least this far inside the mouth, under the front panel
DUST = 60.0              # degrees: a dust flap is folded in when turned at least this far across the mouth
BOX_FLAT = 10.0          # degrees: the box lies on its back within this of level
CLEAR = 0.030            # both grippers at least this far from the box
STILL = 0.02             # m/s
HOLD = 40                # control steps (2 s) the full-score state has to last before the trial ends


def card_start(k: int) -> tuple:
    """Where card ``k`` (0 is the bottom card) lies at the start: position (its centre) and quaternion. The cards'
    length runs along x (away from the robot)."""
    if INBOX:
        z = TABLE + K.WALL + K.CARD_T / 2 + GAP + k * (K.CARD_T + GAP) + float(os.environ.get("TUCK_DROP", "0"))
        return np.array([BOX_XY[0] + K.IN_L - K.CARD_L / 2 - float(os.environ.get("TUCK_BACK", "0.0003")), BOX_XY[1], z]), K.yaw_quat(-math.pi / 2)
    dx, dy, turn = OFFSETS[k]
    z = TOP + K.CARD_T / 2 + GAP + k * (K.CARD_T + GAP)
    return np.array([PILE_XY[0] + dx, PILE_XY[1] + dy, z]), K.yaw_quat(-math.pi / 2 + math.radians(turn))


def _objects() -> list:
    tup = lambda v: tuple(float(x) for x in v)   # noqa: E731
    length = STRIP_X[1] - STRIP_X[0]
    objs = [Board(STRIP, pos=((STRIP_X[0] + STRIP_X[1]) / 2, PILE_XY[1], TABLE + STRIP_T / 2), size=(length, STRIP_W, STRIP_T),
                  color=(0.72, 0.58, 0.40)),
            Board(BLOCK, pos=((BLOCK_X[0] + BLOCK_X[1]) / 2, BOX_XY[1], TABLE + BLOCK_T / 2),
                  size=(BLOCK_X[1] - BLOCK_X[0], BLOCK_W, BLOCK_T), color=(0.72, 0.58, 0.40)),
            TuckBox(BOX, pos=(BOX_XY[0], BOX_XY[1], TABLE + BLOCK_T), size=(K.OUT_L, K.OUT_W, K.OUT_H), color=K.BOX_WHITE,
                    mass=sum(K.PART_MASS.values()))]
    for k, name in enumerate(CARDS):
        pos, quat = card_start(k)
        objs.append(Card(name, pos=tup(pos), quat=quat, size=(K.CARD_W, K.CARD_L, K.CARD_T), mass=K.CARD_MASS,
                         pips=1 if k == COUNT - 1 else 0))
    return objs


OBJECTS = _objects()


# -- what the trial looks like now ------------------------------------------------------------------------------------
_STATE: dict = {}


def _clear() -> None:
    _STATE.update(steps=0, inside=0, flat=COUNT, width=0.0, length=0.0, folds={}, tip=None, tucked=False,
                  dust=False, shut=False, box_tilt=0.0, rest=True, near=1.0, clear=True, held=0, score=0.0,
                  box_pos=(0.0, 0.0, 0.0), box_yaw=0.0, out=[])


_clear()


def sort_cards(cards: dict, box_rot, box_pos) -> dict:
    """Sort the cards. ``cards``: name -> (pos, quat). ``box_rot``, ``box_pos``: the box shell's rotation and origin.
    Returns how many cards are in the box (``inside``: every corner within ``IN_TOL`` of the box's inside space);
    how many of the others lie flat (``flat``); and the size of the smallest upright rectangle, lined up with the
    cards' mean direction, that holds every corner of every card that is not in the box (``width`` across the cards,
    ``length`` along them; 0 if there is none)."""
    R, p = np.asarray(box_rot, float), np.asarray(box_pos, float)
    inside = flat = 0
    pts, dirs, out = [], [], []
    for name, (pos, quat) in cards.items():
        c = K.corners(pos, quat)
        if float(K.in_box((c - p) @ R).max()) <= IN_TOL:
            inside += 1
            continue
        out.append(name)
        if abs(K.back_up(quat)) >= math.cos(math.radians(FLAT)):
            flat += 1
        pts.append(c[:, :2])
        d = K._rotation(quat)[:2, 1]                    # the card's length, seen from above
        a = 2.0 * math.atan2(d[1], d[0])
        dirs.append((math.cos(a), math.sin(a)))
    width = length = 0.0
    if pts:
        a = 0.5 * math.atan2(sum(d[1] for d in dirs), sum(d[0] for d in dirs))
        u = np.array([math.cos(a), math.sin(a)])
        v = np.array([-u[1], u[0]])
        q = np.concatenate(pts)
        length, width = float(np.ptp(q @ u)), float(np.ptp(q @ v))
    return {"inside": inside, "flat": flat, "width": width, "length": length, "out": out}


def box_shut(folds: dict) -> dict:
    """``shut``: the closing flap stands across the mouth. ``tucked``: also the tongue's free edge is inside the box,
    at least ``TUCK`` in from the mouth. ``dust``: both dust flaps are folded in."""
    tip = K.tongue_tip(folds)
    shut = float(folds.get("flap", 0.0)) >= SHUT
    tucked = bool(shut and tip[0] >= TUCK and float(K.in_box([tip])[0]) <= 0.0005)
    dust = bool(float(folds.get("dust_l", 0.0)) >= DUST and float(folds.get("dust_r", 0.0)) <= -DUST)
    return {"shut": shut, "tucked": tucked, "dust": dust, "tip": tip}


def score_from(inside: int, tucked: bool, dust: bool, box_tilt: float, rest: bool, clear: bool) -> float:
    """Pure scoring rule, from the end state.
    1.0   all 52 cards in the box; the flap shut with its tongue tucked inside the front panel and both dust flaps
          folded in under it; the box lying on its back; everything at rest; both grippers at least 3 cm from the box.
    0.75  all 52 cards in the box, but one of the other conditions for 1.0 fails.
    0.5   at least 50 cards in the box.
    0.25  at least 26 cards in the box.
    0     fewer."""
    if inside >= COUNT:
        if tucked and dust and box_tilt <= BOX_FLAT and rest and clear:
            return 1.0
        return 0.75
    if inside >= ALMOST:
        return 0.5
    if inside >= min(HALF, COUNT):
        return 0.25
    return 0.0


@on_reset
def _reset(environment) -> None:
    _clear()


@on_step
def _watch(environment) -> None:
    from yam_arena.scene import object_states   # importable only once the simulator has started

    s = _STATE
    s["steps"] += 1
    st = object_states(environment, list(CARDS) + [BOX])
    box = st[BOX]
    R, p = np.asarray(box.rot, float), np.asarray(box.pos, float)
    cards = {n: (st[n].pos, st[n].quat_xyzw) for n in CARDS}
    out = sort_cards(cards, R, p)
    shut = box_shut(box.folds)
    tilt = math.degrees(math.acos(float(np.clip(R[2, 2], -1.0, 1.0))))
    speed = max(float(np.linalg.norm(st[n].lin_vel)) for n in CARDS)
    rest = bool(speed < STILL and float(np.linalg.norm(box.lin_vel)) < STILL and max(box.speeds.values()) < 10.0)
    hands = np.array([q for side in K.gripper_points(environment) for q in side])
    near = float(K._obb(hands, p + R @ np.array([K.OUT_L / 2, 0.0, K.OUT_H / 2]), R, (K.OUT_L, K.OUT_W, K.OUT_H)).min())
    clear = bool(near >= CLEAR)
    s.update(inside=out["inside"], flat=out["flat"], width=out["width"], length=out["length"], out=out["out"][:6],
             folds={k: round(float(v), 1) for k, v in box.folds.items()}, tip=[round(1000 * float(v), 1) for v in shut["tip"]],
             tucked=shut["tucked"], dust=shut["dust"], shut=shut["shut"], box_tilt=tilt, rest=rest, near=near, clear=clear,
             box_pos=tuple(round(1000 * float(v), 1) for v in p - [0.0, 0.0, TABLE + BLOCK_T]),
             box_yaw=round(math.degrees(math.atan2(R[1, 0], R[0, 0])), 2))
    s["score"] = score_from(out["inside"], shut["tucked"], shut["dust"], tilt, rest, clear)
    s["held"] = s["held"] + 1 if s["score"] >= 1.0 else 0


# -- scoring --------------------------------------------------------------------------------------------------------
def score(objects) -> float:
    """Scored at the end of the trial, from where the cards and the box's flaps are then. See ``score_from``."""
    return float(_STATE["score"])


def success(objects) -> bool:
    return _STATE["held"] >= HOLD


def report(objects) -> dict:
    s = _STATE
    return {"score": score(objects), "lot": LOT, "inside": s["inside"], "flat": s["flat"],
            "width_mm": round(1000 * s["width"], 1), "length_mm": round(1000 * s["length"], 1),
            "folds": dict(s["folds"]), "tip_mm": s["tip"], "shut": s["shut"], "tucked": s["tucked"], "dust": s["dust"],
            "box_tilt": round(float(s["box_tilt"]), 1), "box_mm": list(s["box_pos"]), "box_yaw": s["box_yaw"],
            "rest": s["rest"], "near_mm": round(1000 * float(s["near"]), 1), "clear": s["clear"], "out": list(s["out"])}


def demo(objects=None, seed=None):
    return {}
