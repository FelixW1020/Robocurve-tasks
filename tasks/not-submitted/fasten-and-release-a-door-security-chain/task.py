"""On the station table stands a cut-down section of a door in its frame, shut, with a chain door guard fitted at
its real size: the slotted plate on the door, the chain holder on the frame post beside it, and the chain hanging
from the holder with its end stud parked in the holder's hole. The door opens toward the robot and has a bar pull.

The job is what a person does when someone knocks: put the chain on (take the stud out of the holder, put its head
through the keyhole at the end of the plate's slot and slide it along the slot), pull the door open as far as the
chain lets it, push it shut again, then take the chain off (slide the stud back to the keyhole, lift it out) and
park it in the holder.

Where the door stands changes with ``CHAIN_LOT`` (A or B).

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

import chainkit as K  # noqa: E402
from chainkit import Door, Frame, Link, Stud, on_reset, on_step  # noqa: E402
from yam_arena.task_file import TABLE_TOP  # noqa: E402

SCENE = "station"
SCORE_OVER = "end"
TOP = TABLE_TOP[SCENE]

INSTRUCTION = ("Put the door chain on, pull the door open as far as the chain lets it, push the door shut, then take the "
               "chain off and park its end back in the holder.")

# -- layout (m; x away from the robot, y left, heights above the table) ---------------------------------------------------
LOT = os.environ.get("CHAIN_LOT", "A")
# frame: the point on the table under the door's latch edge, on the plane of the door's inside face. The door's inside
# face looks at the robot; its hinge is 22.3 cm to the left of that point.
LAYOUT = {"A": {"frame": (0.360, -0.070)}, "B": {"frame": (0.345, -0.095)}}[LOT]
FRAME_POS = np.array([LAYOUT["frame"][0], LAYOUT["frame"][1], TOP])

FRAME, DOOR, STUD = "frame", "door", "stud"
LINKS = tuple(f"link_{k}" for k in range(K.LINKS))

# -- scoring -----------------------------------------------------------------------------------------------------------
SHUT_DEG = 2.0           # the door counts as shut within this many degrees
OPEN_EDGE = 0.080        # "opened against the chain": the latch edge at least this far from where it is when shut
CLEAR = 0.030            # both grippers this far from the stud and from the bar pull at the end
STILL, STILL_TURN = 0.02, 0.2    # m/s for the stud, rad/s for the door
HOLD = 20                # control steps (1 s) the full-score state has to last before the trial ends


def _objects() -> list:
    tup = lambda v: tuple(float(x) for x in v)   # noqa: E731
    objs = [Frame(FRAME, pos=tup(FRAME_POS), size=(K.TH, K.HINGE_Y + K.HPOST_W + K.POST_W, K.DH), mass=5.0)]
    dp, dq = K.door_pose(FRAME_POS, 0.0)
    objs.append(Door(DOOR, pos=tup(dp), quat=dq, size=(K.TH, K.DW, K.DH), mass=K.DOOR_MASS, frame=FRAME))
    sp, sq = K.park_pose(FRAME_POS)
    objs.append(Stud(STUD, pos=tup(sp), quat=sq, size=(K.DISC_T + K.NECK_L + K.HEAD_T, K.DISC_D, K.DISC_D), mass=K.STUD_MASS))
    for k, (name, (lp, lq)) in enumerate(zip(LINKS, K.chain_start(FRAME_POS))):
        objs.append(Link(name, pos=tup(lp), quat=lq, size=(K.PITCH, 2 * K.LINK_R, 2 * K.LINK_R), mass=K.LINK_MASS,
                         before=FRAME if k == 0 else LINKS[k - 1], after=STUD if k == K.LINKS - 1 else ""))
    return objs


OBJECTS = _objects()


# -- what the trial looks like now ------------------------------------------------------------------------------------
_STATE: dict = {}


def _clear() -> None:
    _STATE.update(steps=0, on=False, opened=False, off=False, at={}, door=0.0, plate=(0.0, 0.0, 0.0, 0.0),
                  holder=(0.0, 0.0, 0.0), reach=0.0, in_track=False, parked=True, near=0.0, rest=True, end_ok=False,
                  held=0, score=0.0, edge=0.0)


_clear()


def stage(prev: dict, door_deg: float, in_track: bool, fastened: bool, edge: float) -> dict:
    """Pure: carry the three milestones forward by one look at the scene. ``on``: the chain has been put on with the
    door shut. ``opened``: after that, the door has been opened at least 8 cm at its latch edge with the stud still
    in the track. ``off``: after that, the door has been shut again and the stud taken out of the track."""
    shut = abs(door_deg) <= SHUT_DEG
    on = bool(prev.get("on") or (fastened and shut))
    opened = bool(prev.get("opened") or (on and in_track and edge >= OPEN_EDGE))
    off = bool(prev.get("off") or (opened and shut and not in_track))
    return {"on": on, "opened": opened, "off": off}


def end_state(door_deg: float, parked: bool, near: float, stud_speed: float, door_spin: float) -> bool:
    """Pure: how the trial has to end for full score: the door shut, the stud parked in the holder's hole, both
    grippers at least 3 cm from the stud and the bar pull, and nothing moving."""
    return bool(abs(door_deg) <= SHUT_DEG and parked and near >= CLEAR and stud_speed < STILL and door_spin < STILL_TURN)


def score_from(on: bool, opened: bool, off: bool, end_ok: bool) -> float:
    """Pure scoring rule: 0.25 the chain put on with the door shut; 0.5 the door then opened at least 8 cm against
    it; 0.75 the door then shut and the stud taken out of the plate; 1.0 if the trial also ends with the door shut,
    the stud parked in the holder, the grippers clear and nothing moving."""
    if off:
        return 1.0 if end_ok else 0.75
    return 0.5 if opened else (0.25 if on else 0.0)


def _segment_distance(points, a, b) -> float:
    p, a, b = np.asarray(points, float).reshape(-1, 3), np.asarray(a, float), np.asarray(b, float)
    t = np.clip(((p - a) @ (b - a)) / float((b - a) @ (b - a)), 0.0, 1.0)
    return float(np.linalg.norm(p - (a + t[:, None] * (b - a)), axis=1).min())


@on_reset
def _reset(environment) -> None:
    _clear()


@on_step
def _watch(environment) -> None:
    from yam_arena.scene import object_states   # importable only once the simulator has started

    s = _STATE
    s["steps"] += 1
    st = object_states(environment, [DOOR, STUD])
    door, stud = st[DOOR], st[STUD]
    deg = K.door_angle(door.quat_xyzw)
    u, v, w, tilt = K.stud_in_plate(stud.pos, stud.quat_xyzw, door.pos, door.quat_xyzw)
    dy, dz, hw = K.stud_in_holder(stud.pos, FRAME_POS)
    in_track, fast, parked = K.in_track(u, v, w), K.fastened(u, v, w), K.parked(dy, dz, hw)
    edge = K.edge_travel(deg)
    before = {k: s[k] for k in ("on", "opened", "off")}
    now = stage(before, deg, in_track, fast, edge)
    for k in now:
        if now[k] and not before[k]:
            s["at"][k] = s["steps"]
    hands = np.array([p for side in K.gripper_points(environment) for p in side])
    lo = K.place(door.pos, door.quat_xyzw, (-K.TH / 2 - K.PULL_OUT, -K.DW / 2 + K.PULL_IN, -K.PULL_L / 2))
    hi = K.place(door.pos, door.quat_xyzw, (-K.TH / 2 - K.PULL_OUT, -K.DW / 2 + K.PULL_IN, K.PULL_L / 2))
    near = min(float(np.linalg.norm(hands - stud.pos, axis=1).min()), _segment_distance(hands, lo, hi) - K.PULL_D / 2)
    ok = end_state(deg, parked, near, float(np.linalg.norm(stud.lin_vel)), float(np.linalg.norm(door.ang_vel)))
    s.update(now, door=deg, plate=(u, v, w, tilt), holder=(dy, dz, hw), in_track=in_track, parked=parked, near=near,
             end_ok=ok, edge=edge, reach=K.chain_reach(stud.pos, stud.quat_xyzw, FRAME_POS))
    s["score"] = score_from(s["on"], s["opened"], s["off"], ok)
    s["held"] = s["held"] + 1 if s["score"] >= 1.0 else 0


# -- scoring --------------------------------------------------------------------------------------------------------
def score(objects) -> float:
    """0.25: the chain is put on while the door is shut (within 2 degrees): the stud's head is behind the plate's
    slot, at least 10 mm along it from the keyhole's centre. 0.5: after that, the door is opened until its latch edge
    is at least 8 cm from where it is when shut, with the stud still in the plate. 0.75: after that, the door is shut
    again and the stud is taken out of the plate. 1.0: the trial also ends with the door shut, the stud's head parked
    behind the holder's hole, both grippers at least 3 cm from the stud and the bar pull, and nothing moving (the stud
    under 2 cm/s, the door under 0.2 rad/s). 0 otherwise."""
    return float(_STATE["score"])


def success(objects) -> bool:
    return _STATE["held"] >= HOLD


def report(objects) -> dict:
    s = _STATE
    u, v, w, tilt = s["plate"]
    dy, dz, hw = s["holder"]
    return {"score": score(objects), "lot": LOT, "on": s["on"], "opened": s["opened"], "off": s["off"], "end_ok": s["end_ok"],
            "at": dict(s["at"]), "door_deg": round(float(s["door"]), 2), "edge_mm": round(1000 * float(s["edge"]), 1),
            "plate_mm": [round(1000 * float(x), 2) for x in (u, v, w)], "tilt_deg": round(float(tilt), 1),
            "holder_mm": [round(1000 * float(x), 2) for x in (dy, dz, hw)], "in_track": s["in_track"], "parked": s["parked"],
            "reach_mm": round(1000 * float(s["reach"]), 1), "near_mm": round(1000 * float(s["near"]), 1)}


def demo(objects=None, seed=None):
    return {}
