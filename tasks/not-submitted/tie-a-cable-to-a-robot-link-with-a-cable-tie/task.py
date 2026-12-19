"""On the station table: a round tube held level on a stand, pointing at the arms, with a cable lying along its top,
and a nylon cable tie lying flat on the table in front of it. The cable has to be tied to the tube with the tie.

(Scene under construction: this file is the first check of the strap in the simulator.)

Run it:    inspect-robots run --embodiment yam_arena -E task=task.py -E object_jitter=0 --scorer task_score ...
Demo:      python demo.py task.py out_dir
"""

from __future__ import annotations

import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import tiekit as K  # noqa: E402
from tiekit import Tie, Tube, on_reset, on_step  # noqa: E402
from yam_arena.task_file import TABLE_TOP, Box  # noqa: E402

SCENE = "station"
SCORE_OVER = "end"
TOP = TABLE_TOP[SCENE]

INSTRUCTION = "Tie the cable to the tube with the cable tie and pull the tie tight."

# -- layout (m; x forward from the arms, y left, heights above the table) ------------------------------------------------
TUBE_D = 0.028                          # the tube's diameter
TUBE_Z = 0.125                          # its axis, above the table
TUBE_X = (0.260, 0.480)                 # its near (free) end and its far end
TIE_X = 0.270                           # where along the tube the tie goes
STAND = (0.050, 0.050)                  # the stand under the tube's far end: along x, along y
PAD = (0.040, 0.185, 0.012)             # the foam pad the tie lies on: along x, along y, thick
HEAD_OVER = 0.015                       # the tie's head overhangs the pad's right edge: its middle is this far out
TIE_START = (0.170, -0.100)             # the middle of the tie's head; its strap runs to the left (+y) along the pad
TIE_QUAT = (0.0, 0.0, math.sin(math.pi / 4), math.cos(math.pi / 4))   # strap along +y, smooth face up


def _objects() -> list:
    x0, x1 = TUBE_X
    return [
        Tube("tube", pos=((x0 + x1) / 2, 0.0, TOP + TUBE_Z), size=(x1 - x0, TUBE_D, TUBE_D), color=(0.72, 0.73, 0.75)),
        Box("stand", pos=(x1 - STAND[0] / 2, 0.0, TOP + (TUBE_Z - TUBE_D / 2) / 2), size=(STAND[0], STAND[1], TUBE_Z - TUBE_D / 2),
            color=(0.25, 0.27, 0.30)),
        Box("pad", pos=(TIE_START[0], TIE_START[1] + HEAD_OVER + PAD[1] / 2, TOP + PAD[2] / 2), size=PAD, color=(0.15, 0.15, 0.17)),
        Tie("tie", pos=(TIE_START[0], TIE_START[1], TOP + PAD[2] + K.HEAD[2] / 2 + 0.0003), quat=TIE_QUAT,
            size=(K.HEAD[0] + K.STRAP_L, K.HEAD[1], K.HEAD[2]), color=(0.92, 0.92, 0.88)),
    ]


OBJECTS = _objects()

_STATE: dict = {}


def _clear() -> None:
    _STATE.update(steps=0)


_clear()


@on_reset
def _reset(environment) -> None:
    _clear()


@on_step
def _watch(environment) -> None:
    _STATE["steps"] += 1


def score(objects) -> float:
    return 0.0


def success(objects) -> bool:
    return False


def report(objects) -> dict:
    tie = objects["tie"]
    pts = np.asarray(tie.points, float) - [0.0, 0.0, TOP]
    head = np.asarray(tie.pos, float) - [0.0, 0.0, TOP]
    rot = K._rotation(tie.quat_xyzw)
    axis = np.array([0.0, TUBE_Z])
    yz = pts[:, 1:3] - axis
    out = {"head_cm": [round(100 * float(v), 2) for v in head],
           "strap_yz_mm": [[round(1000 * float(v[0]), 1), round(1000 * float(v[1]), 1)] for v in yz[::2]],
           "strap_x_mm": [round(1000 * float(p[0] - TIE_X), 1) for p in pts[::6]],
           "tip_dir_yz": [round(float(v), 3) for v in (K._rotation(tie.quats[-1])[:, 0][1:3])],
           "tip_in_head_mm": [round(1000 * float(v), 1) for v in K.to_local(
               np.asarray(tie.points[-1], float) + K._rotation(tie.quats[-1])[:, 0] * K.SEG / 2, tie.pos, tie.quat_xyzw)],
           "tail_dir_in_head": [round(float(v), 3) for v in K._rotation(tie.quat_xyzw).T @ K._rotation(tie.quats[-1])[:, 0]],
           "head_x_axis": [round(float(v), 3) for v in rot[:, 0]],
           "head_z_axis": [round(float(v), 3) for v in rot[:, 2]],
           "tip_cm": [round(100 * float(v), 2) for v in pts[-1]],
           "mid_cm": [round(100 * float(v), 2) for v in pts[len(pts) // 2]],
           "z_mm": [round(1000 * float(p[2]), 1) for p in pts[::3]],
           "bends_deg": [round(math.degrees(float(v)), 1) for v in tie.bends],
           "lock_mm": round(1000 * float(tie.lock), 1)}
    return out


def demo(objects=None, seed=None):
    return {}
