"""Demo for the tuck-box task, run in the yam_arena embodiment.

    python demo.py task.py out_dir [--mode full|still|square|nohold|unsquared|open|...] [--max-steps N] [--cam 640x352]

What the hands do, in order:

1. Square. The right hand, pointing straight down with its fingers open and one each side of the pile, closes on the
   pile's long sides until its pads are 64 mm apart: every card is pushed into line and the pile ends up midway between
   the fingers, so its place is known from the hand's own position. The hand opens and lifts.
2. Hold the box. The left hand, pointing straight down, closes on the box's side walls behind its middle and stays.
3. Push. The right hand, fingers 52 mm apart and leaning 40 degrees back toward the robot, comes down behind the pile
   with a fingertip each side of the strip and pushes the pile along the strip, off its end, over the box's open flap
   and into the box, until the cards are against the box's bottom end. Two more short pushes, higher up the pile,
   bring home any cards that lagged.
4. Dust flaps. The right hand's closed fingertips push each dust flap in across the mouth.
5. Lift. The left hand lets go, takes the box by its side walls just behind the mouth and raises the mouth end, the
   box turning on its bottom end's lower edge, until the box slopes 20 degrees. The flap is then in the air.
6. Tuck. The right hand, pointing forward and down with one finger above the other, puts its upper fingertip in the
   front panel's thumb notch and its lower finger under the flap, and closes. The lower finger raises the flap; the
   tongue, coming over, meets the underside of the upper finger and is guided down by it into the mouth under the
   front panel. The hand draws back, closes its fingers and pushes the flap the rest of the way shut.
7. Put down. The left hand lowers the box onto its back, lets go and both hands move away.

The script is open loop. Every target comes from the layout constants in the task file and the sizes in ``tuckkit.py``.
The only feedback is each hand's own measured position (the robot's proprioception), used to correct for the arm's sag.
The demo never reads the state of a card or of the box.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

CONTROL_HZ = 20
FULL_OPEN = 0.0939                 # m between the pads at grip command 1.0


def frame(approach, closing) -> np.ndarray:
    """Tool rotation whose approach axis (z) and finger-closing axis (x) point along these world directions."""
    z = np.asarray(approach, float) / np.linalg.norm(approach)
    x = np.asarray(closing, float)
    x = x - z * (x @ z)
    x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])


def gap(width: float) -> float:
    """Grip command (1 open .. 0 closed) for a gap between the pads in metres."""
    return min(1.0, max(0.0, width / FULL_OPEN))


def _rz(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


class Hand:
    """One arm: smooth moves (IK on the URDF), each starting where the last command left it."""

    def __init__(self, name: str, base_pos):
        from yam_arena import ik
        from yam_arena.constants import READY

        self.name, self.base = name, np.asarray(base_pos, float)
        self.q = np.array(READY, float)
        self.grip = 1.0
        self.pos, self.rot = ik.tcp_pose(self.q, self.base)
        self.cmd = np.r_[self.q, self.grip]
        self.worst_mm = self.worst_deg = 0.0

    def _solve(self, pos, rot) -> None:
        from yam_arena import ik

        q, pe, re = ik.solve(pos, ik.matrix_to_quat_xyzw(rot), self.q, base_pos=self.base, iters=60)
        self.q, self.pos, self.rot = q, np.asarray(pos, float), rot
        self.worst_mm = max(self.worst_mm, pe * 1000)
        self.worst_deg = max(self.worst_deg, float(np.degrees(re)))
        self.cmd = np.r_[q, self.grip]

    def set_grip(self, grip: float, duration: float = 0.5):
        """Generator: open or close to ``grip`` in place."""
        from yam_arena import ik

        g0 = self.grip
        n = max(1, round(duration * CONTROL_HZ))
        for k in range(1, n + 1):
            self.grip = g0 + ik.smoothstep(k / n) * (grip - g0)
            self.cmd = np.r_[self.q, self.grip]
            yield

    def move_joints(self, q_goal, duration: float, grip: float | None = None):
        """Generator: swing to joint angles ``q_goal``, every joint moving together."""
        from yam_arena import ik

        q0, g0 = self.q.copy(), self.grip
        g1 = g0 if grip is None else grip
        n = max(1, round(duration * CONTROL_HZ))
        for k in range(1, n + 1):
            s = ik.smoothstep(k / n)
            self.q, self.grip = q0 + s * (np.asarray(q_goal, float) - q0), g0 + s * (g1 - g0)
            self.pos, self.rot = ik.tcp_pose(self.q, self.base)
            self.cmd = np.r_[self.q, self.grip]
            yield


def wait(seconds: float):
    for _ in range(max(1, round(seconds * CONTROL_HZ))):
        yield


def both(*gens):
    """Generator: run several moves side by side until all have finished."""
    live = list(gens)
    while live:
        for g in list(live):
            try:
                next(g)
            except StopIteration:
                live.remove(g)
        if live:
            yield


def best_ik(hand, pos, rot):
    """Joint angles for ``pos``/``rot`` from the best of a few seeds: the one that leaves the joints most room."""
    from yam_arena import ik

    seeds = [hand.q.copy()]
    for q6 in (-1.5, -0.7, 0.7, 1.5):
        s = hand.q.copy()
        s[5] = q6
        seeds.append(s)
    for q1, q5 in ((0.6, 0.8), (-0.6, -0.8), (1.0, 1.2), (-1.0, -1.2)):
        s = hand.q.copy()
        s[0], s[4] = q1, q5
        seeds.append(s)
    best = None
    for seed in seeds:
        q, pe, re = ik.solve(pos, ik.matrix_to_quat_xyzw(rot), seed, base_pos=hand.base, iters=400)
        room = float(np.minimum(q - ik.LOWER, ik.UPPER - q).min())
        cost = (pe > 5e-4 or re > 5e-3, -room)
        if best is None or cost < best[1]:
            best = (q, cost)
    return best[0]




TOOL: dict = {}                          # where each hand's tool point actually is (updated every control step)
TOOLROT: dict = {}                       # ... and which way the hand actually points
GAPS: dict = {}                          # each hand's own measured finger gap (m)
PHASE: dict = {"name": "start"}
SAGS: dict = {}

UP = np.array([0.0, 0.0, 1.0])
TIP = 0.013                              # the fingertips' ends are this far past the tool point
GAIN, BIAS_MAX = 0.25, 0.025             # how fast, and how far, a hand corrects for its own sag
TURN_GAIN, TURN_MAX = 0.15, math.radians(8.0)   # ... and for pointing off the way it is told to

def _rotvec(rot) -> np.ndarray:
    """The rotation vector of a rotation matrix."""
    a = math.acos(float(np.clip((np.trace(rot) - 1.0) / 2.0, -1.0, 1.0)))
    if a < 1e-9:
        return np.zeros(3)
    return np.array([rot[2, 1] - rot[1, 2], rot[0, 2] - rot[2, 0], rot[1, 0] - rot[0, 1]]) * (a / (2.0 * math.sin(a)))


def _turn(vec) -> np.ndarray:
    """The rotation matrix of a rotation vector."""
    a = float(np.linalg.norm(vec))
    if a < 1e-12:
        return np.eye(3)
    k = np.asarray(vec, float) / a
    kx = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]])
    return np.eye(3) + math.sin(a) * kx + (1.0 - math.cos(a)) * (kx @ kx)


def _square(rot) -> np.ndarray:
    """The nearest rotation whose axes are the coordinate axes (the fixed turn between two ways of naming a frame)."""
    out = np.zeros((3, 3))
    m = np.abs(rot).copy()
    for _ in range(3):
        i, j = np.unravel_index(int(np.argmax(m)), m.shape)
        out[i, j] = math.copysign(1.0, rot[i, j])
        m[i, :] = -1.0
        m[:, j] = -1.0
    return out



class Sag:
    """Slowly offsets a hand's command by its measured error, so that its tool point ends up where it is wanted, and
    turns the command by the hand's measured error in direction. While ``press`` is set the correction in height is
    frozen: the hand is then commanded a fixed distance into what it presses on, which sets how hard it presses."""

    def __init__(self, hand):
        self.hand, self.bias, self.want = hand, np.zeros(3), None
        self.live, self.trim, self.want_rot, self.frame, self.off = True, np.zeros(3), None, None, 0.0
        self.press = False
        self.freeze = False                       # in contact: keep the correction as it is

    def measured(self):
        rot = TOOLROT.get(self.hand.name)
        if rot is None:
            return None
        if self.frame is None:                       # found once, while the arm rests at its ready pose
            self.frame = _square(rot.T @ self.hand.rot)
        return rot @ self.frame

    def to(self, pos, rot):
        if self.want is not None and self.hand.name in TOOL:
            step = GAIN * (self.want - TOOL[self.hand.name])
            if self.press:
                step[2] = 0.0
            if self.freeze:
                step[:] = 0.0
            self.bias = np.clip(self.bias + step, -BIAS_MAX, BIAS_MAX)
        got = self.measured()
        if self.want_rot is not None and got is not None:
            err = _rotvec(self.want_rot @ got.T)
            self.off = math.degrees(float(np.linalg.norm(err)))
            if self.live and not self.press and not self.freeze:
                trim = self.trim + TURN_GAIN * err
                size = float(np.linalg.norm(trim))
                self.trim = trim if size <= TURN_MAX else trim * (TURN_MAX / size)
        self.want, self.want_rot = np.asarray(pos, float), rot
        self.hand._solve(self.want + self.bias, _turn(self.trim) @ rot)


def glide(sag, target, seconds: float, rot, grip: float | None = None):
    """Generator: take the hand's tool point in a straight line to ``target``, correcting for sag on the way; with
    ``grip``, open or close to it on the way."""
    from yam_arena import ik

    start = sag.want if sag.want is not None else sag.hand.pos.copy()
    g0 = sag.hand.grip
    n = max(1, round(seconds * CONTROL_HZ))
    for k in range(1, n + 1):
        s = ik.smoothstep(k / n)
        if grip is not None:
            sag.hand.grip = g0 + s * (grip - g0)
        sag.to(start + s * (np.asarray(target, float) - start), rot)
        yield


def stay(sag, seconds: float, grip: float | None = None):
    """Generator: hold the hand where it is told to be; with ``grip``, open or close to it meanwhile."""
    yield from glide(sag, sag.want, seconds, sag.want_rot, grip)


def go(sag, pos, rot, seconds: float, grip: float = 0.0):
    """Generator: swing the arm to a pose it is not yet near, by its joints, then settle on it."""
    yield from sag.hand.move_joints(best_ik(sag.hand, pos, rot), seconds, grip=grip)
    sag.want, sag.bias, sag.trim = None, np.zeros(3), np.zeros(3)
    yield from glide(sag, pos, 0.5, rot)




# -- hands ---------------------------------------------------------------------------------------------------------------
def down_rot(pitch: float = 0.0) -> np.ndarray:
    """A hand pointing down, its fingers closing along y; ``pitch`` degrees leans its body back toward the robot."""
    a = math.radians(pitch)
    return frame((math.sin(a), 0.0, -math.cos(a)), (0.0, -1.0, 0.0))


def side_rot(name: str, roll: float) -> np.ndarray:
    """A hand leaning ``roll`` degrees out to its own side, its fingers closing along x."""
    s = 1.0 if name == "left" else -1.0
    r = math.radians(roll)
    return frame((0.0, -s * math.sin(r), -math.cos(r)), (-s, 0.0, 0.0))


def close_gently(sag, goal: float, lead: float = 0.0006, rate: float = 0.008, limit_s: float = 7.0):
    """Generator: close the fingers to ``goal`` (m between the pads) without squeezing: the commanded gap is never
    more than ``lead`` below the gap the hand itself measures, which keeps the grip force under about
    5 N/mm x lead / 2 a finger. Stops once the measured gap is within 0.4 mm of the goal, or after ``limit_s``."""
    hand = sag.hand
    g = hand.grip * FULL_OPEN
    for _ in range(round(limit_s * CONTROL_HZ)):
        meas = GAPS.get(hand.name, g)
        g = max(goal, g - rate / CONTROL_HZ, meas - lead)
        hand.grip = gap(g)
        sag.to(sag.want, sag.want_rot)
        yield
        if g <= goal + 1e-5 and meas <= goal + 0.0004:
            break


def tool_at(tip, rot) -> np.ndarray:
    """The tool point that puts the middle of the fingertips' end at ``tip``."""
    return np.asarray(tip, float) - TIP * rot[:, 2]


EDGE = float(os.environ.get("TUCK_EDGE", "0.0077"))       # a fingertip's leading edge is this far ahead of its middle (half its width)
SQUEEZE = float(os.environ.get("TUCK_SQUEEZE", "0.0653")) # the pads' gap when the pile is squared: just more than the widest a card can lie (63.5 mm wide, turned up to 0.8 degrees: 64.7 mm), so that no card is ever pinched edge to edge
SQ_START = float(os.environ.get("TUCK_SQ_START", "-0.0070"))   # the squaring hands come down this far right of the middle line: their left pads 40 mm left of it, clear of the pile
SQ_END = float(os.environ.get("TUCK_SQ_END", "-0.01485"))      # ... and push to here: their left pads 32.1 mm left of the middle line, 64.2 mm from the fence
SQ_HALF = float(os.environ.get("TUCK_SQ_HALF", "0.0320"))  # each side's pads stop this far from the pile's middle line (half a card is 31.75 mm)
SQ_LEAD = float(os.environ.get("TUCK_SQ_LEAD", "0.0016"))  # the squaring hands' commanded gap leads their measured gap by this much: about 4 N a finger
SQ_RATE = float(os.environ.get("TUCK_SQ_RATE", "0.004"))   # m/s
SQ_X = float(os.environ.get("TUCK_SQ_X", "0.036"))        # the squaring hands' pads are this far before and beyond the pile's middle
SQ_PITCH = eval(os.environ.get("TUCK_SQ_PITCH", "(30.0, -10.0)"))   # the right hand leans back toward the robot, the left hand away
STOP_BACK = float(os.environ.get("TUCK_STOP_BACK", "0.0105"))      # the backstop hand's middle is this far behind the box's end
PUSH_V = float(os.environ.get("TUCK_PUSH_V", "0.030"))    # m/s
OVER = float(os.environ.get("TUCK_OVER", "0.0020"))       # the push ends this far past where the cards' ends should stop
STOP_Y = float(os.environ.get("TUCK_STOP_Y", "0.020"))    # the backstop hand stands this far left of the box's middle
STOP_ROLL = float(os.environ.get("TUCK_STOP_ROLL", "50"))
ALPHA = 0.0                                               # the box lies level on its block
LIFT = None                                               # ... whose height is the task file's BLOCK_T
GAMMA = float(os.environ.get("TUCK_GAMMA", "25"))         # the tucking hand points this much more steeply than the box slopes
PINCH_IN = float(os.environ.get("TUCK_PINCH_IN", "0.046"))    # the lifting hand takes the box this far behind its mouth (the loaded box's middle)
PINCH_H = float(os.environ.get("TUCK_PINCH_H", "0.017"))  # ... its tool point this high above the table
GUIDE = eval(os.environ.get("TUCK_GUIDE", "(0.002, 0.0201)"))  # the upper fingertip's end, in the box's frame: in from the mouth, up from the floor's underside
G0, G1 = float(os.environ.get("TUCK_G0", "0.030")), float(os.environ.get("TUCK_G1", "0.013"))   # the tucking hand's gap before and after it closes
SHUT_Z = float(os.environ.get("TUCK_SHUT_Z", "0.0146"))    # the height, in the box's frame, at which the flap is pushed shut
SHUT_X = float(os.environ.get("TUCK_SHUT_X", "-0.0008"))  # ... and where that push ends


def box_frame(T, alpha: float, lift: float = 0.0):
    """The box's frame when it is lifted ``lift`` and its mouth end raised so that it slopes ``alpha`` degrees: origin (the middle of its mouth's lower edge, on its underside), x axis (from the mouth into the
    box), z axis."""
    K = T.K
    a = math.radians(alpha)
    edge = np.array([T.BOX_XY[0] + K.OUT_L, T.BOX_XY[1], T.TABLE + lift])
    xb = np.array([math.cos(a), 0.0, -math.sin(a)])
    zb = np.array([math.sin(a), 0.0, math.cos(a)])
    return edge - K.OUT_L * xb, xb, zb


def script(T, left, right, mode: str = "full", idle_s: float = 60.0, phases=None):
    """The demo as a generator: one yield per control step."""
    if mode == "still":
        yield from wait(idle_s)
        return
    K = T.K
    ls, rs = Sag(left), Sag(right)
    SAGS.update(left=ls, right=rs)
    Tb = T.TABLE
    px, py = T.PILE_XY[0], T.BOX_XY[1]                       # the pile's place along the strip; the line it is pushed along (the box's middle)
    bx, by = T.BOX_XY
    plan = list(phases or {"full": ["stop", "push", "dust", "tuck"],
                           "nohold": ["push"],                        # control: the box not held
                           "open": ["stop", "push", "dust"],          # control: flap left open
                           "notuck": ["stop", "push", "dust", "shut"],   # control: flap pushed shut with its tongue left outside
                           }[mode])
    vr = down_rot(0.0)
    park_r = tool_at((0.16, -0.20, Tb + 0.13), vr)
    park_l = tool_at((0.30, 0.22, Tb + 0.13), vr)
    PHASE["name"] = "ready"
    left.grip = right.grip = 1.0
    yield from both(go(ls, park_l, vr, 1.6, grip=1.0), go(rs, park_r, vr, 1.6, grip=1.0))

    # -- 1. square the pile: a hand at each end of it, closing on its long sides ----------------------------------------
    sq = {"right": (down_rot(SQ_PITCH[0]), -SQ_X), "left": (down_rot(SQ_PITCH[1]), SQ_X)}

    def sq_tool(name: str, z_tip: float) -> np.ndarray:
        rot, dx = sq[name]
        lean = math.tan(math.radians(SQ_PITCH[0] if name == "right" else SQ_PITCH[1]))
        mid = T.TOP + 0.0075 - z_tip                          # the pile's mid height above the fingertips' end
        return tool_at((px + dx + mid * lean, 0.0, z_tip), rot)  # the pads' middle, at that height, at px + dx; the hand on the box's middle line

    def square():
        PHASE["name"] = "square in"
        zl = {"right": Tb + 0.0050, "left": Tb + 0.0040}      # a leaning fingertip's lower corner is below its middle
        st = np.array([0.0, SQ_START, 0.0])
        yield from both(go(rs, sq_tool("right", Tb + 0.070) + st, sq["right"][0], 1.6, grip=1.0),
                        go(ls, sq_tool("left", Tb + 0.070) + st, sq["left"][0], 1.6, grip=1.0))
        yield from both(glide(rs, sq_tool("right", zl["right"]) + st, 1.2, sq["right"][0]),
                        glide(ls, sq_tool("left", zl["left"]) + st, 1.2, sq["left"][0]))
        yield from both(stay(rs, 1.2), stay(ls, 1.2))         # long enough for each hand to settle on its own measured place: the two have to line up
        PHASE["name"] = "square push"                         # the left-side pads push the cards against the fence; the other fingers hang outside it
        off = np.array([0.0, SQ_END, 0.0])
        yield from both(glide(rs, sq_tool("right", zl["right"]) + off, 2.2, sq["right"][0]),
                        glide(ls, sq_tool("left", zl["left"]) + off, 2.2, sq["left"][0]))
        yield from both(stay(rs, 0.8), stay(ls, 0.8))
        yield from both(glide(rs, sq_tool("right", zl["right"]) + [0.0, SQ_START, 0.0], 0.8, sq["right"][0]),
                        glide(ls, sq_tool("left", zl["left"]) + [0.0, SQ_START, 0.0], 0.8, sq["left"][0]))
        PHASE["name"] = "square out"
        yield from both(glide(rs, sq_tool("right", Tb + 0.070) + [0.0, SQ_START, 0.0], 0.8, sq["right"][0]),
                        glide(ls, sq_tool("left", Tb + 0.070) + [0.0, SQ_START, 0.0], 0.8, sq["left"][0]))

    # -- 2. a backstop behind the box --------------------------------------------------------------------------------
    sl = side_rot("left", STOP_ROLL)
    stop_tip = np.array([bx + K.OUT_L + STOP_BACK, by + STOP_Y, Tb + T.BLOCK_T + 0.008])

    def stop():
        PHASE["name"] = "stop in"
        yield from go(ls, tool_at(stop_tip + [0.015, 0.0, 0.050], sl), sl, 1.6, grip=0.0)
        yield from glide(ls, tool_at(stop_tip + [0.015, 0.0, 0.0], sl), 0.9, sl)
        yield from glide(ls, tool_at(stop_tip, sl), 0.6, sl)
        yield from stay(ls, 1.0)
        ls.freeze = True

    # -- 3. push the pile into the box ------------------------------------------------------------------------------
    rear = px - K.CARD_L / 2 - T.SPREAD[0]
    home = bx + (K.IN_L - K.CARD_L)                           # where the cards' rear ends stop
    z_strip, z_low = T.TOP + 0.0010, Tb + T.BLOCK_T + K.WALL + 0.0010

    def push():
        PHASE["name"] = "push in"
        x0 = rear - 0.012 - EDGE
        yield from go(rs, tool_at((x0, py, Tb + 0.090), vr), vr, 1.4, grip=0.0)
        yield from glide(rs, tool_at((x0, py, z_strip), vr), 1.0, vr)
        yield from stay(rs, 1.2)
        rs.freeze = True
        PHASE["name"] = "push strip"
        x1 = T.STRIP_X[1] + 0.004 - EDGE                      # the fingertips' leading edge just past the strip's end
        yield from glide(rs, tool_at((x1, py, z_strip), vr), (x1 - x0) / PUSH_V, vr)
        PHASE["name"] = "push drop"
        yield from glide(rs, tool_at((x1 - 0.003, py, z_strip), vr), 0.3, vr)
        yield from glide(rs, tool_at((x1 - 0.003, py, z_low), vr), 0.5, vr)
        PHASE["name"] = "push box"
        x2 = home + OVER - EDGE
        yield from glide(rs, tool_at((x2, py, z_low), vr), (x2 - x1 + 0.003) / PUSH_V, vr)
        yield from stay(rs, 0.4)
        PHASE["name"] = "push out"
        yield from glide(rs, tool_at((x2 - 0.002, py, Tb + 0.090), vr), 0.9, vr)
        rs.freeze = False

    # -- 4. fold the dust flaps in -----------------------------------------------------------------------------------
    def dust():
        for s in (1.0, -1.0):
            PHASE["name"] = "dust " + ("left" if s > 0 else "right")
            x = bx - 0.0038 - EDGE                            # the fingertips' far edge 3.8 mm short of the mouth
            yield from glide(rs, tool_at((x, by + s * 0.056, Tb + 0.080), vr), 0.9, vr, grip=0.0)
            zd = Tb + T.BLOCK_T + K.WALL + 0.004
            yield from glide(rs, tool_at((x, by + s * 0.056, zd), vr), 0.7, vr)
            rs.freeze = True
            yield from glide(rs, tool_at((x, by + s * 0.0165, zd), vr), 1.2, vr)
            yield from glide(rs, tool_at((x, by + s * 0.024, zd), vr), 0.3, vr)
            rs.freeze = False
            yield from glide(rs, tool_at((x, by + s * 0.024, Tb + 0.080), vr), 0.7, vr)
        yield from glide(rs, park_r, 1.0, vr)

    # -- 5. raise the box's mouth end: the loaded box turns on its bottom end's lower edge, which stays on the table ------
    r_pinch = K.OUT_L - PINCH_IN

    def pinch_at(f: float) -> np.ndarray:                     # f: 0 on the table, 1 lifted (and sloped) for the tuck
        a = math.radians(ALPHA * f)
        return np.array([bx + K.OUT_L - r_pinch * math.cos(a) + PINCH_H * math.sin(a), by,
                         Tb + LIFT * f + r_pinch * math.sin(a) + PINCH_H * math.cos(a)])

    def lift():
        PHASE["name"] = "lift regrasp"
        if ls.freeze:
            ls.freeze = False
            yield from glide(ls, tool_at(stop_tip + [0.015, 0.0, 0.050], sl), 0.8, sl)
        yield from go(ls, pinch_at(0.0) + [0.0, 0.0, 0.060], vr, 1.6, grip=1.0)
        yield from glide(ls, pinch_at(0.0), 1.0, vr)
        yield from stay(ls, 1.2)
        ls.freeze = True
        yield from stay(ls, 0.9, grip=gap(K.OUT_W - 0.0016))
        yield from stay(ls, 0.3)
        PHASE["name"] = "lift"
        n = max(2, round(2.0 * CONTROL_HZ))
        for k in range(1, n + 1):
            ls.to(pinch_at(k / n), vr)
            yield
        yield from stay(ls, 0.5)

    # -- 6. tuck the flap --------------------------------------------------------------------------------------------
    def tuck(guide: bool = True):
        o, xb, zb = box_frame(T, ALPHA, T.BLOCK_T)
        d = math.radians(ALPHA + GAMMA)
        a = np.array([math.cos(d), 0.0, -math.sin(d)])        # the hand's approach
        c = np.array([math.sin(d), 0.0, math.cos(d)])         # its closing axis: from the lower finger to the upper
        tr = frame(a, c)
        top = o + GUIDE[0] * xb + GUIDE[1] * zb               # where the upper fingertip's pad ends
        if not guide:                                         # control: the upper finger held clear, above and short of the notch
            top = top - 0.006 * xb + 0.016 * zb

        low = (o + GUIDE[0] * xb + GUIDE[1] * zb) - G0 * c    # where the lower fingertip's pad ends before the hand closes

        def tool_for_gap(g: float) -> np.ndarray:             # the upper pad's end stays at ``top``; the lower finger rises as the hand closes
            if not guide:                                     # ... or, without the guide, the lower finger rises just the same
                return low + (G0 - g) * c * 1.0 + (g / 2) * c - TIP * a
            return top - (g / 2) * c - TIP * a

        PHASE["name"] = "tuck in"
        yield from go(rs, tool_for_gap(G0) - 0.070 * a, tr, 1.8, grip=gap(G0))
        yield from glide(rs, tool_for_gap(G0), 1.5, tr)
        yield from stay(rs, 1.2)
        rs.freeze = True
        PHASE["name"] = "tuck close"
        n = max(2, round(2.2 * CONTROL_HZ))
        for k in range(1, n + 1):
            g = G0 + (G1 - G0) * k / n
            right.grip = gap(g)
            rs.to(tool_for_gap(g), tr)
            yield
        yield from stay(rs, 0.4)
        PHASE["name"] = "tuck out"
        yield from glide(rs, tool_for_gap(G1 + 0.002) - 0.050 * a, 1.2, tr, grip=gap(G1 + 0.002))
        PHASE["name"] = "tuck shut"
        back = o - 0.030 * xb + SHUT_Z * zb
        yield from glide(rs, back - TIP * a, 0.8, tr, grip=0.0)
        yield from glide(rs, o + SHUT_X * xb + SHUT_Z * zb - TIP * a, 1.6, tr)
        yield from stay(rs, 0.4)
        yield from glide(rs, back - 0.030 * a - TIP * a, 1.0, tr)
        rs.freeze = False
        yield from go(rs, park_r, vr, 1.6, grip=1.0)

    # -- 7. put the box down ------------------------------------------------------------------------------------------
    def down():
        PHASE["name"] = "down"
        n = max(2, round(1.8 * CONTROL_HZ))
        for k in range(1, n + 1):
            ls.to(pinch_at(1 - k / n), vr)
            yield
        yield from stay(ls, 0.4)
        yield from stay(ls, 0.6, grip=1.0)
        ls.freeze = False
        yield from glide(ls, pinch_at(0.0) + [0.0, 0.0, 0.070], 0.9, vr)
        yield from glide(ls, park_l, 1.2, vr)

    steps = {"square": square, "stop": stop, "push": push, "dust": dust, "lift": lift, "tuck": tuck,
             "shut": lambda: tuck(guide=False), "down": down}
    k = 0
    while k < len(plan):
        yield from steps[plan[k]]()
        k += 1
    PHASE["name"] = "away"
    ends = []
    if "tuck" in plan or "shut" in plan:
        pass
    if ls.freeze:
        ls.freeze = False
        ends.append(glide(ls, tool_at(stop_tip + [0.015, 0.0, 0.060], sl), 0.8, sl))
    if "dust" not in plan and "tuck" not in plan:
        ends.append(glide(rs, park_r, 1.2, vr))
    if ends:
        yield from both(*ends)
    if "stop" in plan:
        yield from go(ls, park_l, vr, 1.4, grip=1.0)
    yield from wait(3.0)


def _write_mp4(frames, path: Path) -> None:
    import imageio

    with imageio.get_writer(path, fps=CONTROL_HZ, codec="libx264", quality=8, macro_block_size=None,
                            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"]) as w:
        for f in frames:
            w.append_data(f)


def run(task_path: str, out_dir: str, max_steps: int = 2400, record: bool = True, window: bool = False,
        hold_s: float = 1.0, mode: str = "full", every: int = 5, cam: tuple = (320, 176), phases=None) -> dict:
    from inspect_robots import Scene
    from inspect_robots.types import Action
    from inspect_robots_yam.packing import pack
    from yam_arena import station
    from yam_arena.inspect_embodiment import yam_arena_embodiment

    task_path = str(Path(task_path).resolve())
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    emb = yam_arena_embodiment(task=task_path, object_jitter=0, control_hz=CONTROL_HZ, cam_width=cam[0],
                               cam_height=cam[1], headless=not window)
    T = emb.task.module
    obs = emb.reset(Scene(id="tuck-demo", instruction=T.INSTRUCTION))
    left, right = Hand("left", station.BASES["left"]), Hand("right", station.BASES["right"])
    gen = script(T, left, right, mode, idle_s=max_steps / CONTROL_HZ, phases=phases)
    frames: dict[str, list] = {}
    trace = []

    def snap_frames(o) -> None:
        if record:
            for name, img in o.images.items():
                frames.setdefault(name, []).append(np.asarray(img))

    def cards() -> dict:
        """For the record only (never used by the script): where the pile is and how far its cards are out of line."""
        from yam_arena.scene import object_states   # importable only once the simulator has started

        st = object_states(emb._env, list(T.CARDS))
        p = np.array([st[n].pos for n in T.CARDS])
        yaw = [math.degrees(math.atan2(T.K._rotation(st[n].quat_xyzw)[1, 1], T.K._rotation(st[n].quat_xyzw)[0, 1])) for n in T.CARDS]
        return {"x_mm": [round(1000 * float(v), 1) for v in (p[:, 0].min(), p[:, 0].mean(), p[:, 0].max())],
                "y_mm": [round(1000 * float(v), 1) for v in (p[:, 1].min(), p[:, 1].mean(), p[:, 1].max())],
                "z_mm": [round(1000 * float(v - T.TABLE), 1) for v in (p[:, 2].min(), p[:, 2].max())],
                "yaw": [round(min(yaw), 1), round(max(yaw), 1)]}

    def measure() -> None:
        from tuckkit import finger_frames, finger_points

        TOOL["left"], TOOL["right"] = (np.asarray(p, float) for p in finger_points(emb._env))
        TOOLROT["left"], TOOLROT["right"] = finger_frames(emb._env)
        from tuckkit import _np as _n

        for h in ("left", "right"):                 # each hand's own finger gap (its two finger joints)
            robot = emb._env.unwrapped.scene[f"{h}_robot"]
            q, jn = _n(robot.data.joint_pos)[0], list(robot.joint_names)
            GAPS[h] = sum(abs(float(q[jn.index(j)])) for j in ("joint7", "joint8"))

    def hands() -> dict:
        from tuckkit import _np

        out_ = {}
        for h in (left, right):
            robot = emb._env.unwrapped.scene[f"{h.name}_robot"]
            q, jn = _np(robot.data.joint_pos)[0], list(robot.joint_names)
            out_[h.name] = {"tool_mm": [round(1000 * float(v), 1) for v in TOOL[h.name] - [0.0, 0.0, T.TABLE]],
                            "want_mm": [round(1000 * float(v), 1) for v in h.pos - [0.0, 0.0, T.TABLE]],
                            "gap_mm": round(1000 * sum(abs(float(q[jn.index(j)])) for j in ("joint7", "joint8")), 1),
                            "cmd_gap_mm": round(1000 * h.grip * FULL_OPEN, 1)}
        return out_

    snap_frames(obs)
    measure()
    start = {"task": T.report(None), "cards": cards()}
    steps, ended, success, info = 0, None, False, {}
    while steps < max_steps:
        try:
            next(gen)
        except StopIteration:
            ended = steps if ended is None else ended
        res = emb.step(Action(data=pack(left.cmd, right.cmd)))
        steps += 1
        measure()
        info = res.info
        snap_frames(res.observation)
        if steps % every == 0:
            trace.append({"step": steps, "phase": PHASE["name"], "score": info.get("score"), "task": T.report(None),
                          "hands": hands(), "cards": cards()})
        if steps % 20 == 0 and trace:
            t = trace[-1]
            print(f"step {steps} {t['phase']} score {t['score']} {t['task']} cards {t['cards']} L {t['hands']['left']} R {t['hands']['right']}", flush=True)
        if res.terminated:
            success = res.termination_reason == "success"
            break
        if ended is not None and steps - ended >= hold_s * CONTROL_HZ:
            break
    result = {"lot": T.LOT, "mode": mode, "phases": phases,
              "task_score": 1.0 if success else float(info.get("score", 0.0) or 0.0),
              "success": success, "steps": steps, "script_steps": ended,
              "worst_ik": {h.name: {"mm": round(h.worst_mm, 2), "deg": round(h.worst_deg, 2)} for h in (left, right)},
              "start": start, "end": {"task": T.report(None), "cards": cards()}, "trace": trace}
    if record:
        import imageio

        for name, fs in frames.items():
            _write_mp4(fs, out / f"demo_{name}.mp4")
        top = next((c for c in frames if "top" in c), next(iter(frames), None))
        if top:
            imageio.imwrite(out / "setup.png", frames[top][0])
    (out / "result.json").write_text(json.dumps(result, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(json.dumps({k: v for k, v in result.items() if k != "trace"}, default=str), flush=True)
    return result


MODES = ("full", "still", "nohold", "open", "notuck")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("task")
    ap.add_argument("out")
    ap.add_argument("--max-steps", type=int, default=2400)
    ap.add_argument("--window", action="store_true", help="show the Isaac Sim window on the instance's desktop")
    ap.add_argument("--no-record", action="store_true")
    ap.add_argument("--mode", default="full", choices=MODES)
    ap.add_argument("--phases", default="", help="probes: a comma-separated list of steps to run instead of the mode's")
    ap.add_argument("--trace-every", type=int, default=5, help="steps between entries of the trace in result.json")
    ap.add_argument("--cam", default="320x176", help="recorded frame size, e.g. 640x352")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.task).resolve().parent))
    run(a.task, a.out, a.max_steps, record=not a.no_record, window=a.window, mode=a.mode, every=a.trace_every,
        cam=tuple(int(v) for v in a.cam.split("x")), phases=[p for p in a.phases.split(",") if p] or None)
