"""On the station table: five loose dice, a dice cup standing empty, and a padded dice tray.

The job is the start of a turn in any game played with a cup and five dice: gather the dice into the cup, shake it,
and roll them out into the tray so that every die comes to rest flat inside it; then stand the cup back on the table.
The cup is open: a shake that is hard enough to tumble the dice can also throw one out, and a roll that is hard
enough to tumble them across the tray can send one over its 2.5 cm wall. A die that ends leaning on a wall or on
another die is "cocked" and does not count, as in play.

Where things stand changes with ``DICE_LOT`` (A or B); B is the mirror image of A with the positions shifted, so the
other arm is the near one.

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

import dicekit as K  # noqa: E402
from dicekit import Board, Cup, Die, on_reset, on_step  # noqa: E402
from yam_arena.task_file import TABLE_TOP  # noqa: E402

SCENE = "station"
SCORE_OVER = "end"
TOP = TABLE_TOP[SCENE]

INSTRUCTION = ("Put the five dice in the dice cup, shake the cup, and roll the dice out into the tray. "
               "Then stand the cup back on the table.")

# -- layout (m; x away from the robot, y left, heights above the table) ---------------------------------------------------
LOT = os.environ.get("DICE_LOT", "A")
# side: +1 when the cup and the dice are on the robot's left. tray: the tray's centre; its length runs across the
# table (along y). cup: where the cup stands. dice: each die's centre, the angle it is turned through about the
# vertical (degrees) and the face it shows.
LAYOUT = {
    "A": {"side": 1.0, "tray": (0.330, -0.115), "cup": (0.300, 0.125),
          "dice": (((0.165, 0.030), 0.0, 3), ((0.205, 0.090), 30.0, 5), ((0.160, 0.150), -20.0, 1),
                   ((0.200, 0.210), 45.0, 6), ((0.165, 0.270), 10.0, 2))},
    "B": {"side": -1.0, "tray": (0.340, 0.105), "cup": (0.290, -0.135),
          "dice": (((0.200, -0.040), 15.0, 4), ((0.160, -0.100), -35.0, 2), ((0.205, -0.160), 0.0, 6),
                   ((0.165, -0.215), 25.0, 1), ((0.200, -0.275), -10.0, 5))},
}[LOT]
SIDE, TRAY_XY, CUP_XY = LAYOUT["side"], LAYOUT["tray"], LAYOUT["cup"]
TRAY_YAW = math.pi / 2
COUNT = len(LAYOUT["dice"])
GAP = 0.0004                       # loose parts start this far above what they rest on

CUP = "dice_cup"
DICE = tuple(f"die_{k}" for k in range(COUNT))
TRAY = tuple(f"tray_{tag}" for tag, _, _, _ in K.tray_boards(TRAY_XY, TRAY_YAW))

# -- scoring -----------------------------------------------------------------------------------------------------------
LIFTED = 0.020           # the cup is off the table when its lowest point is this far above it
STROKE = 0.030           # a shake stroke: the cup's middle moves this far, then comes back this far
STROKES = 6              # ... this many strokes (three times back and forth)
WINDOW = 80              # ... within this many control steps (4 s)
FLAT = 5.0               # a die lies flat when a face is within this many degrees of level
ON_FLOOR = 0.002         # ... and its centre is within this of half a die above the tray's floor
STILL, STILL_TURN = 0.02, 0.5    # at rest: under these (m/s, rad/s)
UPRIGHT = 10.0           # the cup stands when its axis is within this many degrees of straight up
ON_TABLE = 0.003         # ... and its lowest point is within this of the table top
CLEAR = 0.030            # ... and both grippers are at least this far from it
HOLD = 20                # control steps (1 s) the full-score state has to last before the trial ends

FACE_UP = {1: (0.0, -math.pi / 2, 0.0), 6: (0.0, math.pi / 2, 0.0), 2: (math.pi / 2, 0.0, 0.0), 5: (-math.pi / 2, 0.0, 0.0),
           3: (0.0, 0.0, 0.0), 4: (math.pi, 0.0, 0.0)}      # turns about x then y that bring each face uppermost


def _rx(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])


def _ry(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def cup_start() -> tuple:
    """The cup's position (its middle) and quaternion at the start: standing, mouth up."""
    return np.array([CUP_XY[0], CUP_XY[1], TOP + K.CUP_H / 2 + GAP]), (0.0, 0.0, 0.0, 1.0)


def die_start(k: int) -> tuple:
    (x, y), yaw, face = LAYOUT["dice"][k]
    ax, ay, _ = FACE_UP[face]
    rot = K._rz(math.radians(yaw)) @ _ry(ay) @ _rx(ax)
    return np.array([x, y, TOP + K.DIE / 2 + GAP]), K._quat(rot)


def _objects() -> list:
    tup = lambda v: tuple(float(x) for x in v)   # noqa: E731
    objs = []
    for name, (tag, centre, size, yaw) in zip(TRAY, K.tray_boards(TRAY_XY, TRAY_YAW)):
        objs.append(Board(name, pos=tup(centre + [0.0, 0.0, TOP]), size=tup(size), color=K.TRAY_BROWN,
                          quat=K._quat(K._rz(yaw)), friction=K.TRAY_FRICTION, bounce=K.TRAY_BOUNCE, mass=1.0))
    pos, quat = cup_start()
    objs.append(Cup(CUP, pos=tup(pos), quat=quat, size=(K.CUP_OD, K.CUP_OD, K.CUP_H), mass=K.CUP_MASS, color=K.CUP_BLACK))
    for k, name in enumerate(DICE):
        dp, dq = die_start(k)
        objs.append(Die(name, pos=tup(dp), quat=dq, size=(K.DIE, K.DIE, K.DIE), mass=K.DIE_MASS, color=K.DIE_WHITE))
    return objs


OBJECTS = _objects()


# -- pure rules ---------------------------------------------------------------------------------------------------------
class Shake:
    """Counts the cup's shake strokes. A stroke: the cup's middle moves at least ``STROKE`` from where it last turned
    back, and then comes back at least ``STROKE``. ``shaken`` once ``STROKES`` strokes fall within ``WINDOW`` steps.
    The count starts again whenever ``feed`` is told the cup is not loaded (not off the table with all the dice in)."""

    def __init__(self):
        self.ref = self.far = None
        self.turns: list = []
        self.best = 0
        self.shaken = False

    def reset(self) -> None:
        self.ref = self.far = None
        self.turns = []

    def feed(self, step: int, point, loaded: bool) -> None:
        if not loaded:
            self.reset()
            return
        p = np.asarray(point, float)
        if self.ref is None:
            self.ref, self.far = p, p
            return
        if np.linalg.norm(p - self.ref) > np.linalg.norm(self.far - self.ref):
            self.far = p
        elif np.linalg.norm(p - self.far) >= STROKE and np.linalg.norm(self.far - self.ref) >= STROKE:
            self.turns.append(step)
            self.ref, self.far = self.far, p
        elif np.linalg.norm(p - self.far) >= STROKE:            # it never went a full stroke out: start from here
            self.ref, self.far = p, p
        recent = [t for t in self.turns if step - t < WINDOW]
        self.best = max(self.best, len(recent))
        if len(recent) >= STROKES:
            self.shaken = True


def die_landed(pos, quat, lin_vel, ang_vel) -> bool:
    """A die has landed: in the tray, at rest, flat on the tray's floor (heights above the table)."""
    floor = K.TRAY_FLOOR + K.DIE / 2
    return bool(K.in_tray(pos, TRAY_XY, TRAY_YAW) and K.die_flat(quat, FLAT) and abs(pos[2] - floor) <= ON_FLOOR
                and float(np.linalg.norm(lin_vel)) < STILL and float(np.linalg.norm(ang_vel)) < STILL_TURN)


def cup_dipped(cup_pos, cup_quat) -> bool:
    """Some point of the cup's rim or base is inside the tray below the top of its wall (heights above the table)."""
    pts = K.cup_points() @ K._rotation(cup_quat).T + np.asarray(cup_pos, float)
    wall_top = K.TRAY_FLOOR + K.TRAY_WALL_H
    return any(p[2] < wall_top and K.over_tray(p, TRAY_XY, TRAY_YAW) for p in pts)


def cup_back(tilt: float, low: float, speed: float, spin: float, near: float, over: bool) -> bool:
    """The cup has been stood back: upright within 10 degrees, its lowest point within 3 mm of the table, no part of
    it over the tray, at rest (under 2 cm/s and 0.5 rad/s), and both grippers at least 3 cm from it."""
    return bool(tilt <= UPRIGHT and low <= ON_TABLE and not over and speed < STILL and spin < STILL_TURN and near >= CLEAR)


def score_from(landed: int, shaken: bool, dipped: bool, back: bool) -> float:
    """Pure scoring rule. ``landed``: dice that were rolled from the cup and lie at rest, flat, on the tray's floor.
    0.25 for three or four; 0.5 for all five; 0.75 if, as well, the cup was shaken with the dice in it and never
    went below the top of the tray's wall inside the tray; 1.0 if, as well, the cup has been stood back."""
    if landed < 3:
        return 0.0
    if landed < COUNT:
        return 0.25
    if not shaken or dipped:
        return 0.5
    return 1.0 if back else 0.75


# -- what the trial looks like now ------------------------------------------------------------------------------------
_STATE: dict = {}
_SHAKE = Shake()


def _clear() -> None:
    global _SHAKE
    _SHAKE = Shake()
    _STATE.update(steps=0, rolled=[False] * COUNT, turned=[0.0] * COUNT, prev=[None] * COUNT, in_cup=0, in_tray=0,
                  landed=0, loose=COUNT, shaken=False, strokes=0, dipped=False, back=False, tilt=0.0, low=0.0, near=0.0,
                  held=0, faces=[0] * COUNT, score=0.0)


_clear()


@on_reset
def _reset(environment) -> None:
    _clear()


@on_step
def _watch(environment) -> None:
    from yam_arena.scene import object_states   # importable only once the simulator has started

    s = _STATE
    s["steps"] += 1
    st = object_states(environment, [CUP, *DICE])
    cup = st[CUP]
    up = np.array([0.0, 0.0, TOP])
    cup_pos = cup.pos - up
    pts = K.cup_points() @ K._rotation(cup.quat_xyzw).T + cup_pos
    low = float(pts[:, 2].min())
    lifted = low >= LIFTED
    inside = [K.in_cup(st[d].pos - up, cup_pos, cup.quat_xyzw) for d in DICE]
    for k, d in enumerate(DICE):
        if inside[k] and lifted:
            s["rolled"][k] = True
        rot = K._rotation(st[d].quat_xyzw)
        if s["prev"][k] is not None and inside[k] and lifted:       # how far each die turns while it is in the lifted cup
            c = float(np.clip((np.trace(s["prev"][k].T @ rot) - 1.0) / 2.0, -1.0, 1.0))
            s["turned"][k] += math.degrees(math.acos(c))
        s["prev"][k] = rot
    _SHAKE.feed(s["steps"], cup_pos, lifted and all(inside))
    s["dipped"] = s["dipped"] or cup_dipped(cup_pos, cup.quat_xyzw)
    landed = [s["rolled"][k] and die_landed(st[d].pos - up, st[d].quat_xyzw, st[d].lin_vel, st[d].ang_vel) for k, d in enumerate(DICE)]
    in_tray = sum(K.in_tray(st[d].pos - up, TRAY_XY, TRAY_YAW) for d in DICE)
    hands = np.array([p for side in K.gripper_points(environment) for p in side]) - up
    near = K.cup_distance(hands, cup_pos, cup.quat_xyzw)
    over = any(K.over_tray(p, TRAY_XY, TRAY_YAW) for p in pts)
    tilt = K.cup_tilt(cup.quat_xyzw)
    back = cup_back(tilt, low, float(np.linalg.norm(cup.lin_vel)), float(np.linalg.norm(cup.ang_vel)), near, over)
    s.update(in_cup=sum(inside), in_tray=in_tray, landed=sum(landed), loose=COUNT - sum(inside) - in_tray,
             shaken=_SHAKE.shaken, strokes=_SHAKE.best, back=back, tilt=tilt, low=low, near=near,
             faces=[K.die_top(st[d].quat_xyzw) for d in DICE])
    s["score"] = score_from(s["landed"], s["shaken"], s["dipped"], back)
    s["held"] = s["held"] + 1 if s["score"] >= 1.0 else 0


# -- scoring --------------------------------------------------------------------------------------------------------
def score(objects) -> float:
    """Scored at the end of the trial. A die counts as landed if it was inside the cup at some time while the cup was
    off the table (its lowest point 2 cm up or more), and at the end is in the tray, at rest, flat on the tray's
    floor (a face within 5 degrees of level, its centre 8 mm above the floor to within 2 mm): a die leaning on a wall
    or lying on another die does not count, nor does one put in the tray by hand. Shaken: with all five dice in it and
    off the table, the cup went back and forth three times (six strokes of at least 3 cm, each coming back at least
    3 cm, within 4 s). Dipped: any part of the cup went below the top of the tray's wall inside the tray. Stood back:
    the cup upright within 10 degrees on the table, no part of it over the tray, at rest, both grippers 3 cm away.
    0.25 for three or four dice landed; 0.5 for all five; 0.75 for all five, shaken and not dipped; 1.0 with the cup
    stood back as well; 0 otherwise."""
    return float(_STATE["score"])


def success(objects) -> bool:
    return _STATE["held"] >= HOLD


def report(objects) -> dict:
    s = _STATE
    return {"score": score(objects), "lot": LOT, "in_cup": s["in_cup"], "in_tray": s["in_tray"], "landed": s["landed"],
            "loose": s["loose"], "rolled": sum(s["rolled"]), "shaken": s["shaken"], "strokes": s["strokes"],
            "dipped": s["dipped"], "back": s["back"], "tilt_deg": round(float(s["tilt"]), 1),
            "low_mm": round(1000 * float(s["low"]), 1), "near_mm": round(1000 * float(s["near"]), 1),
            "turned_deg": [round(v) for v in s["turned"]], "faces": list(s["faces"])}


def demo(objects=None, seed=None):
    return {}
