"""On the station table (a medication-room worktop): an Assure Prism multi blood-glucose meter (93 x 56 x 21 mm,
59.6 g) lying on its back, loose, with its strip port toward the arms. To its right a fresh test strip sticks out of
a slit in a foam block, sample tip outward. To its left the control-solution bottle's cap stands on its open end with
one drop of control solution on its top, as the directions for use have it placed (the bottle stands beyond it).

The job is the control-solution check a nurse or nursing assistant runs before a meter is used on residents: push
the strip, contact bars first and facing up, into the port until it is home and the meter comes on; touch the
strip's narrow tip edge to the drop until the meter beeps; wait while it counts down five seconds to a result; lay
the meter down.

The port grips a strip with sprung contacts, as a real one does: a strip pushed at the loose meter slides the meter
away instead of going in, so the meter has to be held. A strip that touched the drop before it was home is a used
strip, and the meter then shows Er1 instead of a result. Nothing here is a simulated liquid: the drop is a small dome
on the cap, and the task works out when the strip's tip is in it.

Two layouts: ``GLUC_LOT=A`` (default) and ``GLUC_LOT=B``.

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

import meterkit as K  # noqa: E402
from meterkit import Cap, Fixed, Meter, Strip, on_reset, on_step  # noqa: E402
from yam_arena.task_file import TABLE_TOP, Cylinder  # noqa: E402

SCENE = "station"
SCORE_OVER = "end"
TOP = TABLE_TOP[SCENE]

INSTRUCTION = ("Run a control-solution check on the glucose meter: push the test strip, contact bars first and facing "
               "up, into the meter's strip port until it is fully in and the meter comes on; touch the strip's narrow "
               "tip to the drop of control solution on the cap until the meter beeps; wait for the result to show, "
               "then lay the meter flat on the table.")

# -- layout (m; x forward from the arms, y left, heights above the worktop) ---------------------------------------------
LOT = os.environ.get("GLUC_LOT", "A")
SHIFT = np.array({"A": (0.0, 0.0), "B": (-0.012, 0.020)}[LOT])           # layout B: everything moved together ...
CAP_SHIFT = np.array({"A": (0.0, 0.0), "B": (0.010, 0.012)}[LOT])        # ... and the cap a little further on

METER_XY = np.array([0.3065, 0.000]) + SHIFT     # the meter's middle; its length along x, its port toward -x
METER_QUAT = (0.0, 0.0, 0.0, 1.0)
MOUTH_X = float(METER_XY[0] - K.METER_L / 2)     # the port's mouth (the meter's end face)

BLOCK_XY = np.array([0.235, -0.150]) + SHIFT     # the foam block's middle
BLOCK = (0.030, 0.030, 0.026)                    # x, y, height
SLIT_Z = 0.020                                   # the slit's mid-height: the strip sticks out level, this high
SLIT_DEPTH = 0.010                               # this much of the strip's contact end is in the slit
SLIT_W, SLIT_H = 0.0072, 0.0009

CAP_XY = np.array([0.215, 0.060]) + SHIFT + CAP_SHIFT
BOTTLE_XY = np.array([0.200, 0.135]) + SHIFT + CAP_SHIFT
BOTTLE_R, BOTTLE_H, BOTTLE_MASS = 0.0085, 0.040, 0.008

METER, STRIP, CAP = "meter", "strip", "cap"

# -- the meter's rules ---------------------------------------------------------------------------------------------------
FILL_S = 0.5                             # the tip has to stay in the drop this long for the strip to fill (beep)
WET_S = 0.1                              # a strip whose tip was in the drop this long is a used strip
COUNT_S = 5.0                            # the meter counts down this long to its result
RESULT = "118"                           # what it then shows (the real figure depends on the strip lot)
SPILL = math.radians(30.0)               # a cap tipped further than this has lost its drop

# -- scoring -----------------------------------------------------------------------------------------------------------
FLAT, DOWN = math.radians(5.0), 0.002    # laid down: the meter within 5 degrees of level, its underside within 2 mm
STILL = 0.02                             # m/s: the meter and the cap are at rest below this
CLEAR = 0.030                            # both grippers this far from the meter and the strip at the end
FELL = -0.05                             # the meter this far below the worktop has gone off the table

SHELL, FOAM, STRIP_WHITE, CAP_WHITE = (0.90, 0.91, 0.92), (0.30, 0.42, 0.62), (0.96, 0.96, 0.94), (0.95, 0.95, 0.95)


def strip_start() -> np.ndarray:
    """The strip's middle at the start: level, contact end in the block's slit, tip toward the arms."""
    face = BLOCK_XY[0] - BLOCK[0] / 2                                   # the block's face toward the arms
    return np.array([face + SLIT_DEPTH - K.STRIP_L / 2, BLOCK_XY[1], TOP + SLIT_Z])


def meter_start() -> np.ndarray:
    return np.array([METER_XY[0], METER_XY[1], TOP + 0.0005])


def cap_start() -> np.ndarray:
    return np.array([CAP_XY[0], CAP_XY[1], TOP + 0.0005])


def tilt(quat) -> float:
    """How far an object's own z leans from straight up (rad)."""
    return float(math.acos(max(-1.0, min(1.0, K._rotation(quat)[2, 2]))))


def laid_down(meter_pos, meter_quat) -> bool:
    """The meter lies on its back on the worktop."""
    return bool(tilt(meter_quat) <= FLAT and abs(float(meter_pos[2]) - TOP) <= DOWN)


def box_gap(p, pos, quat, lo, hi) -> float:
    """The distance from point ``p`` to a box given in an object's own frame (0 inside it)."""
    q = K._rotation(quat).T @ (np.asarray(p, float) - np.asarray(pos, float))
    return float(np.linalg.norm(np.maximum(0.0, np.maximum(np.asarray(lo) - q, q - np.asarray(hi)))))


def _block() -> list:
    """The foam block: a solid foot, a roof over the slit, the slit's two cheeks and its end wall."""
    x, y = float(BLOCK_XY[0]), float(BLOCK_XY[1])
    lo, hi = SLIT_Z - SLIT_H / 2, SLIT_Z + SLIT_H / 2
    face = x - BLOCK[0] / 2
    cheek = (BLOCK[1] - SLIT_W) / 2
    parts = [Fixed("block_foot", pos=(x, y, TOP + lo / 2), size=(BLOCK[0], BLOCK[1], lo), color=FOAM),
             Fixed("block_roof", pos=(x, y, TOP + (hi + BLOCK[2]) / 2), size=(BLOCK[0], BLOCK[1], BLOCK[2] - hi), color=FOAM),
             Fixed("block_end", pos=(face + SLIT_DEPTH + (BLOCK[0] - SLIT_DEPTH) / 2, y, TOP + SLIT_Z),
                   size=(BLOCK[0] - SLIT_DEPTH, SLIT_W, SLIT_H), color=FOAM)]
    for name, sy in (("block_cheek_a", 1.0), ("block_cheek_b", -1.0)):
        parts.append(Fixed(name, pos=(x, y + sy * (SLIT_W / 2 + cheek / 2), TOP + SLIT_Z), size=(BLOCK[0], cheek, SLIT_H),
                           color=FOAM))
    return parts


def _objects() -> list:
    meter = Meter(METER, pos=tuple(float(v) for v in meter_start()), quat=METER_QUAT,
                  size=(K.METER_L, K.METER_W, K.METER_T), color=SHELL)
    strip = Strip(STRIP, pos=tuple(float(v) for v in strip_start()), size=(K.STRIP_L, K.STRIP_W, K.STRIP_T),
                  color=STRIP_WHITE)
    cap = Cap(CAP, pos=tuple(float(v) for v in cap_start()), size=(2 * K.CAP_R, 2 * K.CAP_R, K.CAP_H), color=CAP_WHITE)
    bottle = Cylinder("bottle", pos=(float(BOTTLE_XY[0]), float(BOTTLE_XY[1]), TOP + BOTTLE_H / 2 + 0.0005),
                      color=(0.93, 0.93, 0.90), mass=BOTTLE_MASS, radius=BOTTLE_R, height=BOTTLE_H)
    return [meter, *_block(), strip, cap, bottle]


OBJECTS = _objects()


# -- what happened during the trial ---------------------------------------------------------------------------------
_STATE: dict = {}


def _clear() -> None:
    _STATE.update(steps=0, mode="off", used=False, wet_s=0.0, fill_s=0.0, count_s=0.0, error=False, done=False,
                  spilled=False, fell=False, home=False, laid=False, settled=False, fit=None, tip_in=False, shown=None)


_clear()


def advance(s: dict, home: bool, tip_in: bool, dt: float) -> None:
    """One control step of the meter's own behaviour (pure): ``home`` the strip is fully in the port, ``tip_in`` its
    tip edge is in the drop. Updates ``s`` (see ``_clear``)."""
    if tip_in and s["mode"] != "ready" and not s["used"]:
        s["wet_s"] += dt
        if s["wet_s"] >= WET_S - 1e-9:
            s["used"] = True                         # it took up liquid before the meter asked for it
    elif not tip_in:
        s["wet_s"] = 0.0
    if s["mode"] == "off":
        if home:
            s["mode"] = "error" if s["used"] else "ready"
            s["error"] = s["error"] or s["used"]
    elif not home:
        s["mode"] = "off"                            # the strip came out: the meter switches off
    elif s["mode"] == "ready":
        s["fill_s"] = s["fill_s"] + dt if tip_in else 0.0
        if s["fill_s"] >= FILL_S - 1e-9:
            s["mode"], s["count_s"], s["used"] = "count", 0.0, True
    elif s["mode"] == "count":
        s["count_s"] += dt
        if s["count_s"] >= COUNT_S - 1e-9:
            s["mode"], s["done"] = "result", True


def shows(s: dict) -> tuple:
    """What the display shows in this state: (text, apply-sample mark)."""
    if s["mode"] == "ready":
        return "", True
    if s["mode"] == "count":
        return str(max(1, math.ceil(COUNT_S - s["count_s"] - 1e-9))), False
    if s["mode"] == "result":
        return RESULT, False
    if s["mode"] == "error":
        return "Er1", False
    return "", False


@on_reset
def _reset(environment) -> None:
    _clear()
    K.display(METER, "", False)
    K.show(CAP, "drop", True)
    K.recolor(STRIP, "window", (0.96, 0.90, 0.50))


@on_step
def _watch(environment) -> None:
    from yam_arena.scene import object_states   # importable only once the simulator has started

    s = _STATE
    s["steps"] += 1
    dt = float(environment.unwrapped.step_dt)
    st = object_states(environment, [METER, STRIP, CAP])
    meter, strip, cap = st[METER], st[STRIP], st[CAP]

    if tilt(cap.quat_xyzw) > SPILL and not s["spilled"]:
        s["spilled"] = True
        K.show(CAP, "drop", False)
    s["fell"] = s["fell"] or float(meter.pos[2]) - TOP < FELL
    s["fit"] = K.port_fit(strip.pos, strip.quat_xyzw, meter.pos, meter.quat_xyzw)
    s["home"] = K.seated(s["fit"])
    tip = K.strip_ends(strip.pos, strip.quat_xyzw)["tip"]
    s["tip_in"] = (not s["spilled"]) and K.in_drop(tip, cap.pos, cap.quat_xyzw)
    was_used = s["used"]
    advance(s, s["home"], s["tip_in"], dt)
    if s["used"] and not was_used:
        K.recolor(STRIP, "window", (0.80, 0.10, 0.12))
    if shows(s) != s["shown"]:
        s["shown"] = shows(s)
        K.display(METER, *s["shown"])

    s["laid"] = laid_down(meter.pos, meter.quat_xyzw)
    hands = [p for side in K.gripper_points(environment) for p in side]
    lo, hi = (-K.METER_L / 2 - K.STRIP_L, -K.METER_W / 2, 0.0), (K.METER_L / 2, K.METER_W / 2, K.METER_T)
    clear = all(box_gap(p, meter.pos, meter.quat_xyzw, lo, hi) >= CLEAR for p in hands)
    still = all(float(np.linalg.norm(st[n].lin_vel)) < STILL for n in (METER, CAP))
    s["settled"] = bool(clear and still)


# -- scoring --------------------------------------------------------------------------------------------------------
def score_from(mode: str, done: bool, error: bool, fell: bool, spilled: bool, laid: bool, settled: bool) -> float:
    """Pure scoring rule. ``mode``: what the meter is doing now (``off``, ``ready``: strip home and unused, ``count``:
    sample taken, ``result``, ``error``). ``done``: it has shown a result at some time (the result is stored).
    ``error``: a used strip was put in at some time. ``fell``: the meter went off the table. ``spilled``: the cap was
    tipped over. ``laid``: the meter lies flat on the worktop. ``settled``: the meter and the cap are at rest and both
    grippers are clear of the meter and the strip."""
    if error or fell:
        return 0.0
    if done:
        return 1.0 if (laid and settled and not spilled) else 0.75
    return {"count": 0.5, "ready": 0.25}.get(mode, 0.0)


def score(objects) -> float:
    """0 if a strip that had already touched the drop was put in the meter (it shows Er1), or the meter went off the
    table. Otherwise 0.25 while the meter shows its apply-sample mark (the strip is home: its contact end within 1 mm
    of the port's end wall, contact bars up, and it had not touched the drop); 0.5 while it counts down (with the
    strip home, its tip edge stayed in the drop for 0.5 s); 0.75 once it has shown a result (the 5 s countdown ran
    out with the strip still home). 1.0: it has shown a result and the meter lies flat on the worktop (within 5
    degrees and 2 mm), the cap still stands, the meter and the cap are at rest (under 2 cm/s) and both grippers are at
    least 3 cm from the meter and the strip. A strip pulled out before the result switches the meter off (0)."""
    s = _STATE
    return score_from(s["mode"], s["done"], s["error"], s["fell"], s["spilled"], s["laid"], s["settled"])


def success(objects) -> bool:
    return score(objects) >= 1.0


def report(objects) -> dict:
    s = _STATE
    fit = s["fit"] or {}
    return {"score": score(objects), "lot": LOT, "meter": s["mode"], "shows": s["shown"], "home": s["home"],
            "depth_mm": None if not fit else round(1000 * fit["depth"], 2),
            "side_mm": None if not fit else round(1000 * fit["side"], 2),
            "lift_mm": None if not fit else round(1000 * fit["lift"], 2),
            "skew_deg": None if not fit else round(fit["skew"], 1), "tip_in_drop": s["tip_in"],
            "fill_s": round(s["fill_s"], 2), "count_s": round(s["count_s"], 2), "used": s["used"], "error": s["error"],
            "spilled": s["spilled"], "laid": s["laid"], "settled": s["settled"]}


def demo(objects=None, seed=None):
    return {}
