"""On the station table: one sanitary clamp joint of a food line, taken apart for cleaning. The machine side is a
1 1/2 in outlet ferrule that points down from a drop pipe, 22 cm above the table. The three parts that came off lie
clean beside it: the 90 degree clamp elbow that goes under the outlet (in a rack, its clamp end up), the gasket (on
a peg), and the single-pin clamp (open on a stand, its bolt swung out and its wing nut backed off).

The job is to put the joint back together:

1. the gasket between the outlet's ferrule and the elbow's, its bead in the groove of both faces. The outlet points
   down, so the elbow and the gasket on it have to be held up against it until the clamp holds them;
2. the clamp round both flanges: its two halves closed over the two rims, which only goes if the ferrules are together
   with the gasket in place;
3. the bolt swung into the slot of the other half's lug, the wing nut beyond the lug;
4. the wing nut turned until it bears on the lug and a little more.

Where the outlet and the parts are changes with ``CLAMP_LOT`` (A or B).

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

import clampkit as K  # noqa: E402
from clampkit import Bolt, Elbow, Gasket, Half, Nut, Outlet, on_reset, on_step  # noqa: E402
from yam_arena.task_file import TABLE_TOP, Box, Cylinder  # noqa: E402

SCENE = "station"
SCORE_OVER = "end"
TOP = TABLE_TOP[SCENE]

INSTRUCTION = "The line has been cleaned. Put the joint back together."

# -- layout (m; x away from the robot, y left, heights above the table) ---------------------------------------------------
LOT = os.environ.get("CLAMP_LOT", "A")
# joint: under the outlet's axis; elbow: under the middle of the elbow's upper face in its rack; gasket: the peg;
# clamp: the middle of the clamp's ring on its stand
LAYOUT = {"A": {"joint": (0.320, 0.020), "elbow": (0.260, -0.100), "gasket": (0.200, -0.200), "clamp": (0.460, -0.060)},
          "B": {"joint": (0.330, 0.030), "elbow": (0.268, -0.092), "gasket": (0.215, -0.190), "clamp": (0.466, -0.052)}}[LOT]
ZC = 0.220                               # the gasket's middle plane on the made-up joint
FACE = ZC + K.WEB / 2                    # the outlet's sealing face
POST = 0.340                             # the outlet's post stands this far behind its axis
ELBOW_FACE = 0.165                       # the elbow's upper face in its rack
PRONG_IN, PRONG = 0.0215, (0.082, 0.012, 0.010)     # the rack's two prongs under the elbow's flange: half the gap, size
PRONG_X = -0.019                         # their middle along x from the elbow's axis: they end 22 mm beyond it
PRONG_TOP = ELBOW_FACE - (K.RIM_T + (K.FLANGE_R - PRONG_IN) * math.tan(K.TAPER))    # the flange's back rests on their inner edges
RACK_POST = (0.012, 0.070)               # the post the prongs stand out from (x, y); it is as high as the prongs
REST_BLOCK = (0.009, 0.030)              # the block under the rim of the elbow's lower flange (x, y)
REST_TOP = ELBOW_FACE - (K.ELBOW_A + K.FLANGE_R)
PEG_R, PEG_H = 0.0195, 0.032             # the gasket's peg
STAND_TOP = 0.075                        # the clamp's stand
STAND = (0.162, 0.1095)                  # ... its x and y sizes
STAND_AT = (0.019, 0.04225)              # ... its middle from the middle of the clamp's ring
OPEN0, OUT0 = 125.0, 20.0                # the clamp lies open this far (degrees), its bolt swung out this far, the nut's wings level
REST = 0.0005                            # parts are set down this far above what they lie on
GREY = (0.62, 0.64, 0.66)

OUTLET, ELBOW, GASKET, HELD, SWING, BOLT, NUT = "outlet", "elbow", "gasket", "clamp_held", "clamp_swing", "bolt", "nut"
HINGE, PIVOT, THREAD = f"{SWING}_hinge", f"{BOLT}_pivot", f"{NUT}_thread"
LOOSE = (ELBOW, GASKET, HELD, SWING, BOLT, NUT)

# -- scoring -----------------------------------------------------------------------------------------------------------
ON_AXIS = 0.0015              # the gasket and the elbow's face this near the outlet's axis (m)
FACE_GAP = 0.0010             # the gasket this near the outlet's face, and the elbow's face this near the gasket (m)
SQUARE = 3.0                  # ... and square to the outlet's axis within this (degrees)
RING_OFF, RING_UP, RING_TILT = 0.0020, 0.0015, 4.0   # each half of the clamp on the joint: m off its axis, m up or down, degrees
SHUT = 4.0                    # the clamp counts as closed round the flanges within this many degrees of shut
BOLT_IN = 5.0                 # the bolt lies in the slot within this many degrees
NUT_BEHIND = 0.0010           # ... with the nut's face no more than this far inside the lug's face (m)
BEARING = 0.0004              # the nut bears on the lug: its face this near the lug's (m)
PAST = 0.25                   # ... and has been turned at least this many turns further
CLEAR = 0.030                 # both grippers this far from every part at the end
CONTROL_HZ = 20
REST_S, REST_MOVE, REST_TURN = 0.5, 0.002, 3.0   # at rest: in this long no part has moved this far (m) or turned this much (degrees)


def outlet_pose() -> tuple:
    x, y = LAYOUT["joint"]
    return np.array([x, y, TOP + FACE]), (0.0, 0.0, 0.0, 1.0)


def elbow_start() -> tuple:
    x, y = LAYOUT["elbow"]
    return np.array([x, y, TOP + ELBOW_FACE + REST]), (0.0, 0.0, 0.0, 1.0)


def gasket_start() -> tuple:
    x, y = LAYOUT["gasket"]
    return np.array([x, y, TOP + PEG_H + K.WEB / 2 + REST]), (0.0, 0.0, 0.0, 1.0)


def clamp_start() -> dict:
    """Where the clamp's four parts lie on the stand: {name: (pos, quat)}."""
    x, y = LAYOUT["clamp"]
    held = (np.array([x, y, TOP + STAND_TOP + K.LUG_HALF + REST]), (0.0, 0.0, 0.0, 1.0))
    swing = K.swing_pose(*held, OPEN0)
    bolt = K.bolt_pose(*swing, OUT0)
    return {HELD: held, SWING: swing, BOLT: bolt, NUT: K.nut_pose(*bolt, K.S_START, 90.0)}


def elbow_on_joint() -> tuple:
    """The elbow's pose on the made-up joint: its face one gasket's thickness under the outlet's, its lower end pointing
    away from the robot."""
    p, q = outlet_pose()
    return p - np.array([0.0, 0.0, K.WEB]), q


def _objects() -> list:
    tup = lambda v: tuple(float(x) for x in v)   # noqa: E731
    op, oq = outlet_pose()
    ep, eq = elbow_start()
    gp, gq = gasket_start()
    ex, ey = LAYOUT["elbow"]
    gx, gy = LAYOUT["gasket"]
    cx, cy = LAYOUT["clamp"]
    post_x = ex + PRONG_X - PRONG[0] / 2 - RACK_POST[0] / 2
    out = [Outlet(OUTLET, pos=tup(op), quat=oq, size=(POST + 0.14, 0.14, FACE + K.STUB + K.BAR[1]), drop=FACE, post=POST),
           Box("rack_post", pos=(post_x, ey, TOP + PRONG_TOP / 2), size=(RACK_POST[0], RACK_POST[1], PRONG_TOP), color=GREY),
           Box("rack_rest", pos=(ex + K.ELBOW_A - 0.001, ey, TOP + REST_TOP / 2), size=(REST_BLOCK[0], REST_BLOCK[1], REST_TOP), color=GREY),
           Cylinder("peg", pos=(gx, gy, TOP + PEG_H / 2), radius=PEG_R, height=PEG_H, color=GREY),
           Box("stand", pos=(cx + STAND_AT[0], cy + STAND_AT[1], TOP + STAND_TOP / 2), size=(STAND[0], STAND[1], STAND_TOP), color=GREY)]
    for side, sy in (("l", 1.0), ("r", -1.0)):
        out.append(Box(f"rack_prong_{side}", pos=(ex + PRONG_X, ey + sy * (PRONG_IN + PRONG[1] / 2), TOP + PRONG_TOP - PRONG[2] / 2),
                       size=PRONG, color=GREY))
    out += [Elbow(ELBOW, pos=tup(ep), quat=eq, size=(0.095, 0.051, 0.095)),
            Gasket(GASKET, pos=tup(gp), quat=gq, size=(0.051, 0.051, 0.005))]
    cs = clamp_start()
    out += [Half(HELD, pos=tup(cs[HELD][0]), quat=cs[HELD][1], size=(0.094, 0.035, 0.022), which="held"),
            Half(SWING, pos=tup(cs[SWING][0]), quat=cs[SWING][1], size=(0.098, 0.035, 0.022), which="swing", held=HELD),
            Bolt(BOLT, pos=tup(cs[BOLT][0]), quat=cs[BOLT][1], size=(0.065, 0.010, 0.010), swing=SWING),
            Nut(NUT, pos=tup(cs[NUT][0]), quat=cs[NUT][1], size=(0.040, 0.016, 0.044), bolt=BOLT)]
    return out


OBJECTS = _objects()


# -- what the trial looks like now ------------------------------------------------------------------------------------
_STATE: dict = {}


def _clear() -> None:
    _STATE.update(steps=0, fit={}, held={}, swing={}, open=OPEN0, out=OUT0, seat=1.0, thread={}, made=False, round=False,
                  caught=False, tight=False, released=True, still=True, near=1.0, first={}, seen=[])


_clear()


def made_up(fit: dict) -> bool:
    """The gasket lies on the outlet's face and the elbow's face on the gasket, all three in line."""
    return bool(fit["gasket_off"] <= ON_AXIS and abs(fit["gasket_gap"]) <= FACE_GAP and fit["gasket_tilt"] <= SQUARE
                and fit["elbow_off"] <= ON_AXIS and abs(fit["elbow_gap"]) <= FACE_GAP and fit["elbow_tilt"] <= SQUARE)


def on_joint(ring: dict) -> bool:
    """One half of the clamp sits on the joint: its groove over the two rims."""
    return bool(ring["off"] <= RING_OFF and abs(ring["up"]) <= RING_UP and ring["tilt"] <= RING_TILT)


def clamp_round(held: dict, swing: dict, open_deg: float) -> bool:
    """Both halves of the clamp sit on the joint and the clamp is closed."""
    return bool(on_joint(held) and on_joint(swing) and abs(open_deg) <= SHUT)


def bolt_caught(out_deg: float, along: float, seat: float) -> bool:
    """The bolt lies in the slot with the wing nut beyond the lug."""
    return bool(abs(out_deg) <= BOLT_IN and along >= seat - NUT_BEHIND)


def nut_tight(along: float, seat: float, past: float) -> bool:
    """The wing nut bears on the lug and has been turned further."""
    return bool(abs(along - seat) <= BEARING and past >= PAST)


def at_rest(seen: list) -> bool:
    """Whether every part has been at rest for ``REST_S``. ``seen`` holds one entry per control step, newest last; each
    entry is a list of (position, quaternion) for the loose parts. At rest: over the last ``REST_S`` no part has been
    more than ``REST_MOVE`` from where it is now, or turned more than ``REST_TURN`` degrees from how it lies now."""
    n = int(round(REST_S * CONTROL_HZ))
    if len(seen) < n + 1:
        return False
    now = seen[-1]
    for old in seen[-(n + 1):-1]:
        for (p0, q0), (p1, q1) in zip(old, now):
            if float(np.linalg.norm(np.asarray(p1, float) - np.asarray(p0, float))) > REST_MOVE:
                return False
            dot = min(1.0, abs(float(np.dot(np.asarray(q0, float), np.asarray(q1, float)))))
            if math.degrees(2.0 * math.acos(dot)) > REST_TURN:
                return False
    return True


def score_from(made: bool, round_: bool, caught: bool, tight: bool, released: bool, still: bool) -> float:
    """Pure scoring rule. ``made``: the joint is made up (gasket and elbow on the outlet, in line). ``round_``: the
    clamp is closed round both flanges. ``caught``: the bolt is in the slot with the nut beyond the lug. ``tight``:
    the nut bears on the lug and has been turned further. ``released``, ``still``: both grippers are clear of every
    part and nothing moves."""
    if not made:
        return 0.0
    if not round_:
        return 0.25
    if not caught:
        return 0.5
    if tight and released and still:
        return 1.0
    return 0.75


_POINTS: dict = {}


def part_points(st) -> np.ndarray:
    """Points on the six loose parts (world), for the distance to the grippers."""
    if not _POINTS:
        for name, pieces in ((ELBOW, K.elbow_pieces()), (GASKET, K.gasket_pieces()), (HELD, K.half_pieces("held")),
                             (SWING, K.half_pieces("swing")), (BOLT, K.bolt_pieces()), (NUT, K.nut_pieces())):
            pts = K.piece_points(pieces)
            _POINTS[name] = pts[:: max(1, len(pts) // 160)]
    out = []
    for name, local in _POINTS.items():
        s = st[name]
        out.append(local @ K._rotation(s.quat_xyzw).T + np.asarray(s.pos, float))
    return np.vstack(out)


@on_reset
def _reset(environment) -> None:
    _clear()


@on_step
def _watch(environment) -> None:
    from yam_arena.scene import object_states   # importable only once the simulator has started

    s = _STATE
    s["steps"] += 1
    st = object_states(environment, [OUTLET, *LOOSE])
    o, e, g, h, w, b, n = (st[k] for k in (OUTLET, ELBOW, GASKET, HELD, SWING, BOLT, NUT))
    s["fit"] = K.joint_fit(o.pos, o.quat_xyzw, g.pos, g.quat_xyzw, e.pos, e.quat_xyzw)
    s["held"] = K.ring_fit(h.pos, h.quat_xyzw, o.pos, o.quat_xyzw)
    s["swing"] = K.ring_fit(w.pos, w.quat_xyzw, o.pos, o.quat_xyzw)
    s["open"] = K.swing_open(h.quat_xyzw, w.quat_xyzw)
    s["out"] = K.bolt_out(w.quat_xyzw, b.quat_xyzw)
    s["seat"] = K.seat_distance(h.pos, h.quat_xyzw, b.pos)
    s["thread"] = K.mechanism(THREAD)
    along = K.nut_along(b.pos, b.quat_xyzw, n.pos)
    was = (s["made"], s["round"], s["caught"], s["tight"])
    s["made"] = made_up(s["fit"])
    s["round"] = s["made"] and clamp_round(s["held"], s["swing"], s["open"])
    s["caught"] = s["round"] and bolt_caught(s["out"], along, s["seat"])
    s["tight"] = s["caught"] and nut_tight(along, s["seat"], float(s["thread"].get("past", 0.0)))
    s["along"] = along
    for key, old, new in zip(("made", "round", "caught", "tight"), was, (s["made"], s["round"], s["caught"], s["tight"])):
        if new and not old and key not in s["first"]:
            s["first"][key] = s["steps"]
    hands = np.array([p for side in K.gripper_points(environment) for p in side])
    parts = part_points(st)
    s["near"] = float(np.min(np.linalg.norm(hands[:, None, :] - parts[None, :, :], axis=2)))
    s["released"] = bool(s["near"] >= CLEAR)
    s["seen"].append([(np.array(st[k].pos, float), np.array(st[k].quat_xyzw, float)) for k in LOOSE])
    del s["seen"][:-(int(round(REST_S * CONTROL_HZ)) + 1)]
    s["still"] = at_rest(s["seen"])


# -- scoring --------------------------------------------------------------------------------------------------------
def score(objects) -> float:
    """Scored at the end of the trial, highest row that holds. 0.25: the joint is made up: the gasket lies on the
    outlet's face and the elbow's face on the gasket (each within 1 mm), both centred within 1.5 mm of the outlet's
    axis and square to it within 3 degrees. 0.5: also the clamp is closed round both flanges: each half's ring within
    2 mm of the joint's axis, its middle plane within 1.5 mm of the gasket's, square within 4 degrees, and the two
    halves within 4 degrees of shut. 0.75: also the bolt lies in the slot of the other half's lug (within 5 degrees)
    with the wing nut beyond the lug. 1.0: also the wing nut is tight (its face within 0.4 mm of the lug's and turned
    at least a quarter turn past the point where it first bore on it), both grippers are at least 3 cm from every
    part, and everything is at rest (in the last half second no part has moved more than 2 mm or turned more than
    3 degrees). 0 otherwise."""
    s = _STATE
    return score_from(s["made"], s["round"], s["caught"], s["tight"], s["released"], s["still"])


def success(objects) -> bool:
    return score(objects) >= 1.0


def report(objects) -> dict:
    s = _STATE
    mm = lambda d: {k: (round(1000 * v, 2) if not k.endswith("tilt") else round(v, 1)) for k, v in d.items()}   # noqa: E731
    th = s["thread"]
    return {"score": score(objects), "lot": LOT, "made": s["made"], "round": s["round"], "caught": s["caught"], "tight": s["tight"],
            "released": s["released"], "still": s["still"], "fit": mm(s["fit"]), "held": mm(s["held"]), "swing": mm(s["swing"]),
            "open_deg": round(float(s["open"]), 1), "bolt_out_deg": round(float(s["out"]), 1), "seat_mm": round(1000 * float(s["seat"]), 2),
            "nut_mm": round(1000 * float(s.get("along", 0.0)), 2),
            "thread": {"turns": round(float(th.get("turns", 0.0)), 3), "past": round(float(th.get("past", 0.0)), 3),
                       "target_mm": round(1000 * float(th.get("target", K.S_START)), 2)},
            "near_mm": round(1000 * s["near"], 1), "first": dict(s["first"])}


def demo(objects=None, seed=None):
    return {}
