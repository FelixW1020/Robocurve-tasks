"""On the station table stands a polystyrene head form on a wood block, facing the robot. To the robot's left a
child's bicycle helmet rests on a low stand (a length of square post), facing the same way, its chin strap unbuckled:
the two halves of the strap hang from under its sides and lie on the table, one ending in the buckle's socket and the
other in its plug.

The job: put the helmet on the head, level and facing forward, and fasten the chin buckle under the chin. Then let go.

Where the head and the stand are changes with ``HELM_LOT`` (A or B). ``HELM_RIG=probe`` builds a test rig instead: no
helmet, the two halves of the chin strap hanging from where a seated helmet would hold them.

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

import helmkit as K  # noqa: E402
from helmkit import Half, Head, Helmet, Link, Post, Prong, on_reset, on_step  # noqa: E402
from yam_arena.task_file import TABLE_TOP  # noqa: E402

SCENE = "station"
SCORE_OVER = "end"
TOP = TABLE_TOP[SCENE]

INSTRUCTION = "Put the bike helmet on the head and fasten its chin buckle."

# -- layout (m; x away from the robot, y left, heights above the table) ---------------------------------------------------
LOT = os.environ.get("HELM_LOT", "A")
RIG = os.environ.get("HELM_RIG", "full")
HEAD_AT = np.array({"A": (0.280, 0.000), "B": (0.285, 0.008)}[LOT])        # the head's axis
POST_AT = np.array({"A": (0.200, 0.220), "B": (0.206, 0.226)}[LOT])        # the stand's middle

HEAD, POST, HELMET, SOCKET, PLUG = "head", "post", "helmet", "socket", "plug"
PRONGS = ("prong_l", "prong_r")
LEFT_LINKS = tuple(f"lstrap_{k}" for k in range(K.LINKS))     # the strap on the robot's left (+y) ends in the socket
RIGHT_LINKS = tuple(f"rstrap_{k}" for k in range(K.LINKS))    # the strap on the robot's right ends in the plug
TRACE = (SOCKET, PLUG) if RIG == "probe" else (HELMET, SOCKET, PLUG)

# -- scoring -----------------------------------------------------------------------------------------------------------
ON_HEAD = (0.030, 0.020)          # on the head: the helmet's middle within 3 cm of where it sits, no more than 2 cm high
RIM = (0.005, 0.040)              # level and forward: the front rim this far above the brow line (one to two fingers)
TILT, YAW = 8.0, 15.0             # ... its rim plane within 8 degrees of level, its front within 15 degrees of the head's
CHIN_BOX = (0.030, 0.045)         # under the chin: the buckle's middle within 3 cm of the head's midline, 0 to 4.5 cm below the chin
CHIN_X = 0.050                    # ... and no further than 5 cm behind or in front of the chin's point
TWISTED = 180.0                   # a strap is twisted when its pieces turn more than half a turn between helmet and buckle
CLEAR = 0.030                     # both grippers this far from the helmet and from the buckle
STILL = 0.020                     # m/s: the helmet and the buckle at rest
FLOOR = 0.050                     # a part this far below the table's top has fallen off it
BACKWARDS = 90.0


def head_pos() -> np.ndarray:
    return np.array([HEAD_AT[0], HEAD_AT[1], TOP])


def post_pos() -> np.ndarray:
    return np.array([POST_AT[0], POST_AT[1], TOP])


def helmet_start() -> tuple:
    if RIG == "probe":
        return K.seated_pose(head_pos())
    return K.on_post(post_pos())


def _objects() -> list:
    tup = lambda v: tuple(float(x) for x in v)   # noqa: E731
    hp = head_pos()
    objs = [Head(HEAD, pos=tup(hp), size=(0.19, 0.16, K.RISE + K.HEAD_H), mass=K.HEAD_MASS)]
    sp, sq = helmet_start()
    rot = K._rotation(sq)
    holder = HELMET
    if RIG == "probe":
        holder = HEAD
    else:
        objs.append(Post(POST, pos=tup(post_pos()), size=K.POST, mass=1.0))
        objs.append(Helmet(HELMET, pos=tup(sp), quat=sq, size=(2 * K.A_OUT, 2 * K.B_OUT, K.C_OUT), mass=K.HELMET_MASS))
    for side, names, half, kind in ((1.0, LEFT_LINKS, SOCKET, "socket"), (-1.0, RIGHT_LINKS, PLUG, "plug")):
        anchor = sp + rot @ K.divider(side)
        links, halves = K.strap_start(anchor) if RIG == "probe" else K.strap_on_table(anchor, side, TOP)
        at = tup(anchor - hp) if RIG == "probe" else ()
        for k, (lp, lq) in enumerate(links):
            objs.append(Link(names[k], pos=tup(lp), quat=lq, size=(K.PITCH, K.WEB_W, 2 * K.LINK_R), mass=K.LINK_MASS,
                             before=holder if k == 0 else names[k - 1], after=half if k == K.LINKS - 1 else "", side=side,
                             at=at if k == 0 else ()))
        pos, quat = halves[kind]
        objs.append(Half(half, pos=tup(pos), quat=quat, size=K.SOCKET if kind == "socket" else K.PLUG_BODY, mass=K.HALF_MASS, kind=kind))
        if kind == "plug":
            for name, s in zip(PRONGS, (1.0, -1.0)):
                objs.append(Prong(name, pos=tup(K.place(pos, quat, K.prong_origin(s))), quat=quat, size=K.PRONG, mass=0.0005, plug=PLUG, side=s))
    return objs


OBJECTS = _objects()

# -- what the trial looks like now ------------------------------------------------------------------------------------
_STATE: dict = {}
_HELMET_PTS = K.helmet_points()


def _clear() -> None:
    _STATE.update(steps=0, broken=None, mate={"depth": -1.0, "off": 1.0, "lean": 180.0}, pressed=(0.0, 0.0), latched=False,
                  peak=0.0, fit={"rim": 0.0, "tilt": 0.0, "yaw": 0.0, "off": 1.0, "up": 1.0}, on_head=False, level=False,
                  under_chin=False, twist=(0.0, 0.0), twisted=False, gap=1.0, released=False, still=False, axes=None,
                  buckle=(0.0, 0.0, 0.0))


_clear()


def score_from(on_head: bool, level: bool, fastened: bool, twisted: bool, released: bool, still: bool, broken) -> float:
    """Pure scoring rule. ``on_head``: the helmet rests on the head and no gripper is on it. ``level``: it is level and
    faces forward, its front rim one to two fingers above the brow line. ``fastened``: the buckle is latched and hangs
    under the chin. ``twisted``: a strap is twisted more than half a turn. ``released``: both grippers are clear of the
    helmet and the buckle. ``still``: helmet and buckle are at rest. ``broken``: something fell off the table, or the
    buckle was fastened with the helmet on backwards."""
    if broken or not on_head:
        return 0.0
    if not level:
        return 0.25
    if not fastened:
        return 0.5
    if twisted or not (released and still):
        return 0.75
    return 1.0


@on_reset
def _reset(environment) -> None:
    _clear()


def _strap_twist(obj, names, holder, half) -> float:
    total = K.twist_between(holder.quat_xyzw, obj[names[0]].quat_xyzw, start=K.hang_frame())
    for a, b in zip(names[:-1], names[1:]):
        total += K.twist_between(obj[a].quat_xyzw, obj[b].quat_xyzw)
    return total + K.twist_between(obj[names[-1]].quat_xyzw, half.quat_xyzw)


@on_step
def _watch(environment) -> None:
    from yam_arena.scene import object_states   # importable only once the simulator has started

    st = _STATE
    st["steps"] += 1
    names = [SOCKET, PLUG, *PRONGS, *LEFT_LINKS, *RIGHT_LINKS] + ([] if RIG == "probe" else [HELMET])
    obj = object_states(environment, names)
    so, pl = obj[SOCKET], obj[PLUG]
    st["mate"] = K.mate_state(pl.pos, pl.quat_xyzw, so.pos, so.quat_xyzw)
    st["axes"] = [[round(float(v), 2) for v in K._rotation(o.quat_xyzw)[:, c]] for o in (pl, so) for c in (0, 2)]
    st["pressed"] = tuple(K.prong_pressed(obj[n].pos, pl.pos, pl.quat_xyzw, s) for n, s in zip(PRONGS, (1.0, -1.0)))
    st["peak"] = max(st["peak"], *st["pressed"])
    st["latched"] = bool(K.latched(pl.pos, pl.quat_xyzw, so.pos, so.quat_xyzw, st["pressed"]))
    hp = head_pos()
    mid = (np.asarray(so.pos, float) + np.asarray(pl.pos, float)) / 2
    chin = hp + K.chin_point()
    st["buckle"] = tuple(float(v) for v in mid - chin)
    st["under_chin"] = bool(abs(mid[1] - chin[1]) <= CHIN_BOX[0] and 0.0 <= chin[2] - mid[2] <= CHIN_BOX[1] and abs(mid[0] - chin[0]) <= CHIN_X)
    hands = np.array([p for side in K.gripper_points(environment) for p in side])
    gaps = [min(float(np.linalg.norm(hands - np.asarray(o.pos, float), axis=1).min()) for o in (so, pl))]
    if RIG == "probe":
        st["on_head"] = st["level"] = True
        st["twist"] = (0.0, 0.0)
        moving = max(float(np.linalg.norm(so.lin_vel)), float(np.linalg.norm(pl.lin_vel)))
    else:
        he = obj[HELMET]
        st["fit"] = K.helmet_fit(he.pos, he.quat_xyzw, hp)
        pts = _HELMET_PTS @ K._rotation(he.quat_xyzw).T + np.asarray(he.pos, float)
        gaps.append(float(np.sqrt(((hands[:, None] - pts[None]) ** 2).sum(-1)).min()))
        st["twist"] = (_strap_twist(obj, LEFT_LINKS, he, so), _strap_twist(obj, RIGHT_LINKS, he, pl))
        moving = max(float(np.linalg.norm(so.lin_vel)), float(np.linalg.norm(pl.lin_vel)), float(np.linalg.norm(he.lin_vel)))
        f = st["fit"]
        helmet_free = gaps[-1] >= CLEAR
        st["on_head"] = bool(f["off"] <= ON_HEAD[0] and abs(f["up"]) <= ON_HEAD[1] and helmet_free)
        st["level"] = bool(st["on_head"] and RIM[0] <= f["rim"] <= RIM[1] and f["tilt"] <= TILT and abs(f["yaw"]) <= YAW)
        for name, part in ((HELMET, he), (SOCKET, so), (PLUG, pl)):
            if float(part.pos[2]) < TOP - FLOOR and not st["broken"]:
                st["broken"] = f"the {name} fell off the table at step {st['steps']}"
        if st["latched"] and abs(f["yaw"]) > BACKWARDS and f["off"] <= ON_HEAD[0] and not st["broken"]:
            st["broken"] = f"the buckle was fastened with the helmet on backwards at step {st['steps']}"
    st["twisted"] = bool(max(abs(t) for t in st["twist"]) > TWISTED)
    st["gap"] = min(gaps)
    st["released"] = bool(st["gap"] >= CLEAR)
    st["still"] = bool(moving < STILL)


# -- scoring --------------------------------------------------------------------------------------------------------
def score(objects) -> float:
    """Scored at the end of the trial. 0 unless the helmet rests on the head with no gripper on it (its middle within
    3 cm of where it sits, grippers 3 cm clear). Then 0.25. 0.5 if it is also level and faces forward: front rim 0.5 to
    4 cm above the brow line, rim plane within 8 degrees of level, front within 15 degrees of the head's. 0.75 if also
    the buckle is latched and hangs under the chin (its middle within 3 cm of the head's midline, 0 to 4.5 cm below the
    chin and within 5 cm of the chin's point front to back) but a strap is twisted more than half a turn, or a gripper
    is within 3 cm of the helmet or the buckle, or they are still moving. 1.0: all of that with neither strap twisted,
    both grippers clear and everything at rest (under 2 cm/s). The whole trial scores 0 if the helmet or a buckle half
    ends off the table (5 cm below its top), or the buckle is fastened with the helmet on backwards."""
    st = _STATE
    return score_from(st["on_head"], st["level"], st["latched"] and st["under_chin"], st["twisted"], st["released"], st["still"], st["broken"])


def success(objects) -> bool:
    return RIG != "probe" and score(objects) >= 1.0


def report(objects) -> dict:
    st = _STATE
    f = st["fit"]
    return {"score": score(objects), "lot": LOT, "broken": st["broken"], "on_head": st["on_head"], "level": st["level"],
            "rim_mm": round(1000 * f["rim"], 1), "tilt_deg": round(f["tilt"], 1), "yaw_deg": round(f["yaw"], 1),
            "off_mm": round(1000 * f["off"], 1), "up_mm": round(1000 * f["up"], 1),
            "latched": st["latched"], "under_chin": st["under_chin"], "depth_mm": round(1000 * st["mate"]["depth"], 1),
            "side_mm": round(1000 * st["mate"]["off"], 1), "lean_deg": round(st["mate"]["lean"], 1),
            "pressed_mm": [round(1000 * p, 2) for p in st["pressed"]], "peak_mm": round(1000 * st["peak"], 2),
            "buckle_from_chin_mm": [round(1000 * v, 1) for v in st["buckle"]], "twist_deg": [round(t, 0) for t in st["twist"]],
            "released": st["released"], "still": st["still"], "gripper_gap_mm": round(1000 * st["gap"], 1),
            "axes": st["axes"]}


def demo(objects=None, seed=None):
    return {}
