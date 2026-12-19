"""On the station table (a kitchen worktop): a tall glass packed with crushed ice and water, and standing in it a
bimetal pocket thermometer of the kind every commercial kitchen keeps (1.75 in dial, 5 in stem, 0 to 220 F), its stem
down in the ice. Its red sheath is slid on crossways as a handle, the sheath's wrench round the hex calibration nut
under the dial's head, and sticks out to the left over the glass's rim.

In ice water the thermometer should read 32 F. It does not: it reads several degrees high or low, a different amount
from trial to trial (``THERMO_LOT=A`` or ``B``). The job is the ice-point calibration: hold the nut still with the
sheath and turn the dial's head on it until the pointer reads 32 F, without taking the stem out of the ice, then let
go. Turning the head with the handle left free only turns the whole thermometer round in the ice and changes nothing.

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

import thermokit as K  # noqa: E402
from thermokit import Glass, Thermometer, on_reset, on_step  # noqa: E402
from yam_arena.task_file import TABLE_TOP  # noqa: E402

SCENE = "station"
SCORE_OVER = "end"
TOP = TABLE_TOP[SCENE]

INSTRUCTION = ("The dial thermometer standing in the ice water is out of calibration. Hold its red sheath handle still and "
               "turn the dial's head until the pointer reads 32 degrees F, keeping the stem in the ice, then let go.")

# -- the thermometer's error ------------------------------------------------------------------------------------------
LOT = os.environ.get("THERMO_LOT", "A")
OFFSET = {"A": 6.0, "B": -5.0}[LOT]      # degrees F the dial reads high at the start (A reads 38, B reads 27)
T_ICE, T_ROOM = 32.0, 70.0
TAU_IN, TAU_OUT = 6.0, 20.0              # s: how fast the sensing end follows the ice water / the room's air

# -- layout (m; x forward from the arms, y left, heights above the worktop) ---------------------------------------------
GLASS_XY = np.array([0.220, -0.080])
GLASS_IN, GLASS_H = 0.076, 0.132         # inside diameter, height
GLASS_WALL, GLASS_BASE = 0.003, 0.005
ICE_TOP = 0.115                          # ice and water stand this high
TIP_REST = 0.010                         # the stem's tip rests on ice this far above the worktop (5 mm of ice under it)
HANDLE_DIR = np.array([0.0, 1.0, 0.0])   # the handle sticks out to the left

THERMO, GLASS = "thermometer", "ice_glass"

# -- scoring -----------------------------------------------------------------------------------------------------------
TOL = 2.0                                # F: a food thermometer must read within 2 F
NEAR = 3.5                               # F: half marks
BETTER = 1.0                             # F: the least improvement that counts
UPRIGHT = math.radians(15.0)             # the stem within this of plumb
STILL, STILL_TURN = 0.01, 0.05           # m/s and rad/s
CLEAR = 0.030                            # both grippers this far from the thermometer at the end


def tip_start() -> np.ndarray:
    """The stem's tip at the start, resting in the ice."""
    return np.array([GLASS_XY[0], GLASS_XY[1], TOP + TIP_REST + 0.0005])


def shown(sense_f: float, head_rad: float, offset: float = OFFSET) -> float:
    """What the pointer reads on the dial (F): what the sensing end feels, plus the dial's error, which turning the
    head (``head_rad``, counter-clockwise from above) changes by one degree F per 1.36 degrees of turn."""
    return sense_f + cal_error(head_rad, offset)


def cal_error(head_rad: float, offset: float = OFFSET) -> float:
    """How far out the thermometer is (F, positive: reads high) with its head turned ``head_rad`` from the start."""
    return offset + math.degrees(head_rad) / K.DEG_PER_F


def needed_turn(error_f: float) -> float:
    """The turn of the head (rad, counter-clockwise from above) that takes out an error of ``error_f``."""
    return -math.radians(error_f * K.DEG_PER_F)


def pointer_angle(sense_f: float) -> float:
    """The pointer's joint angle (rad): it swings clockwise as the sensing end warms."""
    return -math.radians((sense_f - T_ICE) * K.DEG_PER_F)


def stem_points(tip, quat) -> dict:
    """Points of a thermometer whose stem's tip is at ``tip``: its ``dimple``, the ``top`` of its head, the far
    ``end`` of its handle and the stem's ``axis``."""
    tip, rot = np.asarray(tip, float), K._rotation(quat)
    return {"tip": tip, "axis": rot[:, 2], "dimple": tip + rot @ np.array([0.0, 0.0, K.DIMPLE]),
            "top": tip + rot @ np.array([0.0, 0.0, K.HEAD_Z + K.HEAD_H]),
            "nut": tip + rot @ np.array([0.0, 0.0, K.NUT_Z + K.NUT_H / 2]),
            "end": tip + rot @ np.array([0.0, K.HANDLE[1] - K.HANDLE_BACK, K.NUT_Z + K.NUT_H / 2])}


def in_ice(tip, quat) -> bool:
    """The sensing end (tip to dimple) is in the ice water, and the stem stands within 15 degrees of plumb."""
    p = stem_points(tip, quat)

    def inside(q) -> bool:
        return bool(np.linalg.norm(q[:2] - GLASS_XY) < GLASS_IN / 2 and GLASS_BASE <= q[2] - TOP <= ICE_TOP)

    return inside(p["tip"]) and inside(p["dimple"]) and float(p["axis"][2]) >= math.cos(UPRIGHT)


def _objects() -> list:
    glass = Glass(GLASS, pos=(float(GLASS_XY[0]), float(GLASS_XY[1]), TOP), size=(GLASS_IN, GLASS_IN, GLASS_H),
                  wall=GLASS_WALL, base=GLASS_BASE, ice=ICE_TOP, floor=TIP_REST)
    thermo = Thermometer(THERMO, pos=tuple(float(v) for v in tip_start()), offset=OFFSET,
                         size=(2 * K.HEAD_R, K.HANDLE[1], K.HEAD_Z + K.HEAD_H))
    return [glass, thermo]


OBJECTS = _objects()


# -- what happened during the trial ---------------------------------------------------------------------------------
_STATE: dict = {}


def _clear() -> None:
    _STATE.update(steps=0, sense=T_ICE, head=0.0, error=OFFSET, in_ice=True, settled=False, fell=False, friction=None,
                  tip=None)


_clear()


@on_reset
def _reset(environment) -> None:
    _clear()
    _STATE["friction"] = K.set_friction(environment, THERMO, "head", K.HEAD_FRICTION)
    K.set_target(environment, THERMO, "pointer", pointer_angle(T_ICE))


@on_step
def _watch(environment) -> None:
    from yam_arena.scene import object_states   # importable only once the simulator has started

    s = _STATE
    s["steps"] += 1
    dt = float(environment.unwrapped.step_dt)
    st = object_states(environment, [THERMO])[THERMO]
    pts = stem_points(st.pos, st.quat_xyzw)
    s["tip"] = pts["tip"]
    s["head"] = float(st.joints["head"])
    s["error"] = cal_error(s["head"])

    # the sensing end follows the ice water while it is in it, the room's air otherwise; the pointer shows it
    s["in_ice"] = in_ice(st.pos, st.quat_xyzw)
    goal, tau = (T_ICE, TAU_IN) if s["in_ice"] else (T_ROOM, TAU_OUT)
    s["sense"] = goal + (s["sense"] - goal) * math.exp(-dt / tau)
    K.set_target(environment, THERMO, "pointer", pointer_angle(s["sense"]))

    if float(pts["tip"][2]) - TOP < -0.05:
        s["fell"] = True
    hands = [p for side in K.gripper_points(environment) for p in side]
    clear = all(K.segment_distance(p, pts["tip"], pts["top"]) >= CLEAR and K.segment_distance(p, pts["nut"], pts["end"]) >= CLEAR
                for p in hands)
    still = float(np.linalg.norm(st.lin_vel)) < STILL and abs(float(st.joint_vel["head"])) < STILL_TURN
    s["settled"] = bool(clear and still)


# -- scoring --------------------------------------------------------------------------------------------------------
def score_from(error: float, start: float, standing_in_ice: bool, settled: bool, fell: bool = False) -> float:
    """Pure scoring rule. ``error``: how far out the thermometer is now (F, either sign); ``start``: how far out it
    was at the start. ``standing_in_ice``: its sensing end is in the ice water and its stem within 15 degrees of
    plumb. ``settled``: it is at rest and both grippers are clear of it. ``fell``: it went off the table."""
    e, e0 = abs(error), abs(start)
    if fell:
        return 0.0
    if e <= TOL:
        return 1.0 if (standing_in_ice and settled) else 0.75
    if e <= e0 - BETTER:
        return 0.5 if e <= NEAR else 0.25
    return 0.0


def score(objects) -> float:
    """By how far out the thermometer is at the end (the reading it gives in ice water, less 32 F): 1.0 within 2 F,
    with the thermometer standing in the ice (sensing end under, stem within 15 degrees of plumb), at rest (under
    1 cm/s, head turning under 0.05 rad/s) and both grippers at least 3 cm from it. 0.75 within 2 F but not yet
    left standing and released. 0.5 within 3.5 F and at least 1 F closer than at the start. 0.25 at least 1 F
    closer. 0 otherwise (unchanged or worse), or if the thermometer went off the table."""
    s = _STATE
    return score_from(s["error"], OFFSET, s["in_ice"], s["settled"], s["fell"])


def success(objects) -> bool:
    return score(objects) >= 1.0


def report(objects) -> dict:
    s = _STATE
    tip = s["tip"]
    return {"score": score(objects), "lot": LOT, "reads_f": round(shown(s["sense"], s["head"]), 2),
            "error_f": round(s["error"], 2), "head_deg": round(math.degrees(s["head"]), 2),
            "sense_f": round(s["sense"], 2), "in_ice": s["in_ice"], "settled": s["settled"], "fell": s["fell"],
            "joint_friction_set": s["friction"],
            "tip_mm": None if tip is None else [round(1000 * float(v), 1) for v in tip - [0.0, 0.0, TOP]]}


def demo(objects=None, seed=None):
    return {}
