"""On the station table: two drilled aluminium strips lapped on a bench block, two spring fasteners standing in a
block beside them, and the pliers that set such fasteners, on their stand.

The job is the one a sheet-metal worker does before riveting: pin the sheets together through their drilled holes so
that they cannot shift. Each fastener is taken in the pliers by its flange, the pliers are squeezed so that its two
prongs come out and close, the prongs are put through both holes, and the pliers are let go, so that the fastener's
own spring draws the prongs back and clamps the strips between them and its body.

Where things stand changes with ``CLECO_LOT`` (A or B).

Run it:    inspect-robots run --embodiment yam_arena -E task=task.py -E object_jitter=0 --scorer task_score ...
Demo:      python demo.py task.py out_dir
"""

from __future__ import annotations

import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import clecokit as K  # noqa: E402
from clecokit import Barrel, Bench, Lever, Prong, Rack, Stand, Stem, Strip, on_reset, on_step  # noqa: E402
from yam_arena.task_file import TABLE_TOP  # noqa: E402

SCENE = "station"
SCORE_OVER = "end"
TOP = TABLE_TOP[SCENE]

INSTRUCTION = ("Pin the two strips together with the two fasteners, using the pliers: one fastener through each pair "
               "of holes. Then put the pliers down.")

# -- layout (m; x away from the robot, y left, heights above the table) ---------------------------------------------------
LOT = os.environ.get("CLECO_LOT", "A")
# work: the middle of the lapped strips. rack: the middle of the fasteners' block. stand: the pliers' pivot pin.
LAYOUT = {
    "A": {"work": (0.415, -0.015), "rack": (0.415, -0.075), "stand": (0.270, 0.045)},
    "B": {"work": (0.405, -0.020), "rack": (0.420, -0.080), "stand": (0.265, 0.040)},
}[LOT]
WORK_XY, RACK_XY, STAND_XY = LAYOUT["work"], LAYOUT["rack"], LAYOUT["stand"]
WORK_H = 0.1252                    # the lower strip's top face above the table
PIN_H = WORK_H + K.STRIP[2] + K.L_LOW - K.FORK_T / 2          # the pliers' pivot pin when a fastener they hold is seated
RACK_H = PIN_H + K.FORK_T / 2 - (K.L_LOW - K.SOCKET[1])       # the block's top: its fasteners' flanges are at the same height
RACK_XS = (-K.HOLE_PITCH / 2, K.HOLE_PITCH / 2)
GAP = 0.0003                       # loose parts start this far above what they rest on

BENCH, UPPER, RACK, STAND, FORK, PAD = "bench", "upper_strip", "rack", "stand", "pliers_fork", "pliers_pad"
FASTENERS = ("f1", "f2")
SEATED_AT_START = tuple(x for x in os.environ.get("CLECO_SEATED", "").split(",") if x)
PARTS = ("barrel", "stem", "prong_a", "prong_b")

# -- scoring -----------------------------------------------------------------------------------------------------------
ON_AXIS = 0.5            # mm: the fastener's nose from the hole's axis
SEATED = 0.5             # mm: its nose above the upper strip
TIGHT = 0.3              # mm: the gap between the strips at the hole
BEHIND = 0.0             # mm: both steps at or below the lower strip's underside ...
CAUGHT = 0.2             # mm: ... and at least this far outside the hole's edge
CLEAR = 0.030            # m: both grippers this far from the pliers and the fasteners
HOLD = 20                # control steps (1 s) the full-score state has to last before the trial ends


def lower_frame() -> tuple:
    return np.array([WORK_XY[0], WORK_XY[1], TOP + WORK_H]), (0.0, 0.0, 0.0, 1.0)


def upper_start() -> tuple:
    return np.array([WORK_XY[0], WORK_XY[1], TOP + WORK_H + K.STRIP[2] / 2 + GAP]), (0.0, 0.0, 0.0, 1.0)


def hole(k: int) -> np.ndarray:
    """The top of hole pair ``k`` (the upper strip's top face, as it starts)."""
    return np.array([WORK_XY[0] + K.hole_xs()[k], WORK_XY[1], TOP + WORK_H + K.STRIP[2]])


def socket(k: int) -> np.ndarray:
    """Where fastener ``k``'s nose rests in the block."""
    return np.array([RACK_XY[0] + RACK_XS[k], RACK_XY[1], TOP + RACK_H - K.SOCKET[1]])


def pliers_start() -> tuple:
    return np.array([STAND_XY[0], STAND_XY[1], TOP + PIN_H + GAP]), (0.0, 0.0, 0.0, 1.0)


def _objects() -> list:
    tup = lambda v: tuple(float(x) for x in v)   # noqa: E731
    lp, lq = lower_frame()
    up, uq = upper_start()
    objs = [Bench(BENCH, pos=tup(lp), quat=lq, size=(0.16, 0.07, WORK_H), height=WORK_H),
            Strip(UPPER, pos=tup(up), quat=uq, size=K.STRIP),
            Rack(RACK, pos=(RACK_XY[0], RACK_XY[1], TOP + RACK_H), size=(0.09, 0.04, RACK_H), height=RACK_H, xs=RACK_XS),
            Stand(STAND, pos=(STAND_XY[0], STAND_XY[1], TOP + PIN_H), size=(0.10, 0.04, PIN_H), height=PIN_H)]
    pp, pq = pliers_start()
    objs.append(Lever(FORK, pos=tup(pp), quat=pq, size=(0.19, 0.02, 0.07), which="fork"))
    objs.append(Lever(PAD, pos=tup(pp), quat=pq, size=(0.19, 0.02, 0.07), which="pad", fork=FORK))
    for k, f in enumerate(FASTENERS):
        bp, bq = socket(k) + [0.0, 0.0, GAP], (0.0, 0.0, 0.0, 1.0)
        sp, sq = K.stem_pose(bp, bq, 0.0)
        if f in SEATED_AT_START:          # test rigs only: this fastener starts pinned in hole pair k
            bp = hole(k) + [0.0, 0.0, GAP]
            sp, sq = K.stem_pose(bp, bq, 2 * K.STRIP[2] + GAP - (K.PRONG_L - K.HINGE[1] - K.STEP_UP) + 0.001)   # steps 1 mm behind the strips
        objs.append(Barrel(f"{f}_barrel", pos=tup(bp), quat=bq, size=(0.014, 0.014, 0.046)))
        objs.append(Stem(f"{f}_stem", pos=tup(sp), quat=sq, size=(0.007, 0.007, 0.016), barrel=f"{f}_barrel"))
        for tag, side, mate in (("a", 1, "b"), ("b", -1, "a")):
            gp, gq = K.prong_pose(sp, sq, side, 0.0)
            objs.append(Prong(f"{f}_prong_{tag}", pos=tup(gp), quat=gq, size=(0.003, 0.003, 0.03), stem=f"{f}_stem", side=side, mate=f"{f}_prong_{mate}"))
    return objs


OBJECTS = _objects()
NAMES = [UPPER, FORK, PAD] + [f"{f}_{p}" for f in FASTENERS for p in PARTS]

# -- what the trial looks like now ------------------------------------------------------------------------------------
_STATE: dict = {}


def _clear() -> None:
    _STATE.update(steps=0, fits=[{} for _ in FASTENERS], clamped=[False for _ in FASTENERS], squeeze=0.0, pliers=[0, 0, 0], near=0.0,
                  down=False, held=0, score=0.0)


_clear()


def is_clamped(f: dict) -> bool:
    """A fastener pins the strips (pure): its nose within 0.5 mm of the hole's axis and of the upper strip's top face,
    the strips within 0.3 mm of each other there, and both prongs' steps behind the lower strip, at least 0.2 mm
    outside the hole's edge."""
    return bool(f and f["off_mm"] <= ON_AXIS and abs(f["nose_mm"]) <= SEATED and f["gap_mm"] <= TIGHT
                and min(f["below_mm"]) >= BEHIND and min(f["outside_mm"]) >= CAUGHT)


def score_from(clamped, down: bool) -> float:
    """Pure scoring rule: 0.4 for each fastener that pins the strips (in different hole pairs), and 0.2 more when
    both do and the pliers have been put down with both grippers clear."""
    n = int(sum(bool(c) for c in clamped))
    return 0.4 * n + (0.2 if n == len(clamped) and down else 0.0)


@on_reset
def _reset(environment) -> None:
    _clear()


@on_step
def _watch(environment) -> None:
    from yam_arena.scene import object_states   # importable only once the simulator has started

    s = _STATE
    s["steps"] += 1
    st = object_states(environment, NAMES)
    lp, lq = lower_frame()
    up = st[UPPER]
    fits, holes = [], []
    for f in FASTENERS:
        b, m, a, c = (st[f"{f}_{p}"] for p in PARTS)
        tips = [K.prong_tip(a.pos, a.quat_xyzw, 1), K.prong_tip(c.pos, c.quat_xyzw, -1)]
        d = K.fit(b.pos, b.quat_xyzw, m.pos, tips, up.pos, up.quat_xyzw, lp, lq)
        d["closed_deg"] = [K.prong_closed(m.quat_xyzw, a.quat_xyzw, 1), K.prong_closed(m.quat_xyzw, c.quat_xyzw, -1)]
        d["nose"] = [round(1000 * float(v), 1) for v in b.pos - [0.0, 0.0, TOP]]
        fits.append(d)
    clamped = [is_clamped(d) for d in fits]
    if all(clamped) and fits[0]["hole"] == fits[1]["hole"]:
        clamped[1] = False
    fk, pd = st[FORK], st[PAD]
    hands = np.array([p for side in K.gripper_points(environment) for p in side])
    parts = np.array([st[n].pos for n in NAMES if n != UPPER])
    near = float(np.min(np.linalg.norm(hands[:, None, :] - parts[None, :, :], axis=2)))
    hlo = min(float(fk.low[2]), float(pd.low[2]))
    still = float(np.linalg.norm(fk.lin_vel)) < 0.02
    s["upper"] = [round(1000 * float(v), 2) for v in up.pos - [0.0, 0.0, TOP]] + [round(float(np.degrees(np.arccos(np.clip(K._rotation(up.quat_xyzw)[2, 2], -1, 1)))), 2)]
    fr = K._rotation(fk.quat_xyzw)
    s["pitch"] = [round(float(np.degrees(np.arcsin(np.clip(-fr[2, 0], -1, 1)))), 2), round(float(np.degrees(np.arctan2(fr[1, 0], fr[0, 0]))), 2),
                  round(float(np.degrees(np.arcsin(np.clip(fr[2, 1], -1, 1)))), 2)]      # nose up, yaw, roll (deg)
    s.update(fits=fits, clamped=clamped, squeeze=K.jaw_squeezed(fk.quat_xyzw, pd.quat_xyzw),
             pliers=[round(1000 * float(v), 1) for v in fk.pos - [0.0, 0.0, TOP]], near=near, down=bool(still and near >= CLEAR))
    s["score"] = score_from(clamped, s["down"])
    s["held"] = s["held"] + 1 if s["score"] >= 1.0 else 0


def score(objects) -> float:
    return float(_STATE["score"])


def success(objects) -> bool:
    return _STATE["held"] >= HOLD


def report(objects) -> dict:
    s = _STATE
    rnd = lambda d: {k: ([round(float(x), 2) for x in v] if isinstance(v, list) else (round(float(v), 2) if isinstance(v, float) else v)) for k, v in d.items()}   # noqa: E731
    return {"score": score(objects), "lot": LOT, "clamped": list(s["clamped"]), "down": s["down"], "squeeze_deg": round(float(s["squeeze"]), 2),
            "pliers_mm": s["pliers"], "near_mm": round(1000 * float(s["near"]), 1), "upper_mm_tilt": s.get("upper"), "pliers_deg": s.get("pitch"), "fits": [rnd(d) for d in s["fits"]]}


def demo(objects=None, seed=None):
    return {}
