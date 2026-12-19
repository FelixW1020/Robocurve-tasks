"""Demo for the sanitary clamp joint task, run in the yam_arena embodiment.

    python demo.py task.py out_dir [--window] [--max-steps 3000] [--no-record] [--mode full|nogasket|offgasket|low|nohold|loose|still]

1. The right hand takes the gasket off its peg by its rim, from above, and lays it on the upper face of the elbow in
   the rack.
2. The left hand takes the elbow by its bend, a finger above and a finger below, its pads along the tube. It lifts
   the elbow out of the rack, carries it under the outlet and raises it until the gasket is against the outlet's
   face, and holds it there, pushing up.
3. The right hand takes the open clamp off its stand by the half with the slotted lug, a finger above and a finger
   below the ring, carries it level to the right of the joint and slides that half onto the two flanges. It lets go.
   The left hand lets go of the bend, sinks, backs off, and props the elbow up from underneath with its shut
   fingers under the rim of the elbow's lower flange.
4. With its fingers shut and side by side the right hand reaches behind the joint and sweeps the other half of the
   clamp round the back of the joint toward the robot.
5. It takes the wing nut end on, by the tips of its wings, and stays in line with the bolt as it draws the swing
   half shut with the bolt held out past the other lug, then swings the bolt into the lug's slot.
6. In the same hold it turns the nut a quarter turn, then half a turn at a time, three times, letting go and turning
   back in between. Both hands move away.

Controls: ``--mode nogasket`` leaves the gasket on its peg. ``--mode offgasket`` lays the gasket 8 mm off the middle
of the elbow's face. ``--mode low`` holds the elbow 15 mm short of the outlet. ``--mode nohold`` lets go of the elbow
before the clamp goes on. ``--mode loose`` stops before the wing nut is turned. ``--mode still`` keeps both arms still.

Every target comes from the layout constants in the task file and the sizes in ``clampkit.py``. The only feedback is
the hands' own measured positions (the robot's proprioception), used to correct for sag. The demo never reads a
part's state.
"""
from __future__ import annotations

import argparse
import json
import math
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


def together(*moves):
    """Generator: run several moves side by side until the longest is done."""
    moves = list(moves)
    while moves:
        for m in list(moves):
            try:
                next(m)
            except StopIteration:
                moves.remove(m)
        if moves:
            yield


TOOL: dict = {}                          # where each hand's tool point actually is (updated every control step)
TOOLR: dict = {}                         # ... and how the hand is actually turned (its rotation, as the robot measures it)
UP = np.array([0.0, 0.0, 1.0])
DOWN = (0.0, 0.0, -1.0)
GAIN, BIAS_MAX = 0.25, 0.020             # how fast, and how far, a hand corrects for its own sag
GAIN_R, TWIST_MAX = 0.15, math.radians(10.0)    # ... and for the tilt a load gives it
PAD_TIP = 0.013                          # the fingertips' ends are this far past the tool point

# -- the gasket ----------------------------------------------------------------------------------------------------------
PINCH_UP = 0.008                         # the tool point above the gasket's middle plane: its rim is then on the pads' flats
G_OPEN, G_HOLD = 0.064, 0.047            # pads astride the 50.5 mm gasket, and commanded onto it
G_OVER = 0.010                           # the gasket is carried this far above where it will lie
G_DROP = 0.0015                          # ... and let go this far above it
G_OFF = 0.008                            # (a control run) the gasket is laid this far off the middle
# -- the elbow -----------------------------------------------------------------------------------------------------------
HOLD_X = 0.040                           # the left hand takes the elbow's lower leg this far from its upright axis: on the bend,
#                                          clear of the lower flange; the hand is rolled so that its pads lie along the tube there
E_SETTLE = (0.0031, 0.0018)              # the elbow settles this far along x and y in the closing pads (seen in the simulator)
E_OPEN, E_HOLD = 0.062, 0.022            # pads astride the 38 mm tube, and commanded onto it (40 N)
E_LEAD = 0.100                           # the left hand comes in from this far to the left
E_FREE, E_ASIDE = 0.010, 0.046           # out of the rack: up this far, then away from the robot this far (past the prongs' ends)
E_UNDER = 0.020                          # the elbow is brought under the outlet this far below where it will sit
E_PUSH = 0.003                           # ... and pushed up this far past it
E_LOW = 0.015                            # (a control run) the elbow is held this far short of the outlet
E_DOWN, E_OUT = 0.010, 0.060             # letting go: the hand sinks this far, then backs off this far
PROP_UNDER, PROP_PUSH = 0.015, 0.008     # then it props the elbow: shut fingers come in this far under the lower flange's rim, and push up this far past it
FINGER_HALF = 0.0054                     # half the shut fingers' height at their tips
# -- the clamp -----------------------------------------------------------------------------------------------------------
GRIP_R = 0.036                           # the tool point's distance from the ring's middle on the held half: the fingertips end 4 mm from the tube
C_OPEN, C_HOLD = 0.045, 0.001            # pads astride the 19 mm ring, and commanded hard onto it (45 N): the clamp hangs to one side of the hand
C_LEAD = 0.085                           # the right hand slides onto the ring from this far toward the robot
PRE = 0.075                              # the held half goes onto the joint from this far to the right
C_PUSH = 0.002                           # ... and is pushed on this far past its seat
C_BACK = 0.085                           # the tool point's distance to the right of the joint's axis once it has let go
TURN_AT = (-0.060, -0.110)               # where the right hand turns from pointing left toward the nut, from the joint's axis (x, y)
NUT_LEAD = 0.022                         # it comes onto the nut along the bolt from this far back
BEHIND, SW_Y, SW_END = 0.112, 0.020, 0.057   # the sweep: the tool point starts this far behind the axis, this far left of it, and ends here
SWEPT = 59.0                             # the sweep leaves the clamp open about this far (degrees): where the shut fingers' side meets the ring
OUT_HIGH = 55.0                          # the bolt is held out this far while the swing half closes, to pass the other lug
POINT_MAX = 85.0                         # the right hand never points further right than this many degrees from straight left
W_OPEN, W_HOLD = 0.070, 0.034            # pads astride the 44 mm wings, and commanded onto their tips
W_LEAD = 0.060                           # the hand comes onto the wings from this far back
TIP_BACK = 0.003                         # on the nut, the tool point is this far beyond the wings' middle: the fingertips stay clear of the ring
BITES, BITE_DEG, TURN_RATE = 3, 180.0, 60.0   # after the first quarter turn, half a turn at a time; degrees a second
N_OPEN = 0.062                           # pads this far apart to turn back round the wings


def level(approach, roll_deg: float = 0.0) -> np.ndarray:
    """A level hand's rotation: its fingers point along ``approach`` (horizontal); at roll 0 one finger is above the
    other, and the roll (degrees) turns the hand clockwise about ``approach`` as seen from behind it."""
    a = np.asarray(approach, float) / np.linalg.norm(approach)
    t = math.radians(roll_deg)
    return frame(a, UP * math.cos(t) + np.cross(a, UP) * math.sin(t))


def rotvec(rot) -> np.ndarray:
    """A rotation as its axis times its angle (rad)."""
    c = max(-1.0, min(1.0, (float(np.trace(rot)) - 1.0) / 2.0))
    a = math.acos(c)
    if a < 1e-9:
        return np.zeros(3)
    return np.array([rot[2, 1] - rot[1, 2], rot[0, 2] - rot[2, 0], rot[1, 0] - rot[0, 1]]) * a / (2.0 * math.sin(a))


def turn_of(vec) -> np.ndarray:
    a = float(np.linalg.norm(vec))
    return np.eye(3) if a < 1e-12 else axis_turn(vec, math.degrees(a))


class Sag:
    """Slowly offsets the hand's command by its measured error, in place and in tilt, so that its tool point ends up
    where it is wanted and the hand stands as it is wanted (a loaded arm sags and its wrist gives). While ``frozen``
    (the hand is pressing on something) the offsets stay as they are."""

    def __init__(self, hand):
        self.hand, self.bias, self.want, self.frozen = hand, np.zeros(3), None, False
        self.twist, self.rwant = np.zeros(3), None

    def to(self, pos, rot):
        if self.want is not None and not self.frozen:
            self.bias = np.clip(self.bias + GAIN * (self.want - TOOL[self.hand.name]), -BIAS_MAX, BIAS_MAX)
            if self.hand.name in TOOLR:
                self.twist = self.twist + GAIN_R * rotvec(self.rwant @ TOOLR[self.hand.name].T)
                size = float(np.linalg.norm(self.twist))
                if size > TWIST_MAX:
                    self.twist *= TWIST_MAX / size
        self.want, self.rwant = np.asarray(pos, float), np.asarray(rot, float)
        self.hand._solve(self.want + self.bias, turn_of(self.twist) @ self.rwant)


def glide(sag, target, seconds: float, rot, rot_from=None):
    """Generator: take the hand's tool point in a straight line to ``target``, correcting for sag on the way. With
    ``rot_from`` the hand also turns from that rotation to ``rot``."""
    from yam_arena import ik

    start = sag.want if sag.want is not None else sag.hand.pos.copy()
    n = max(1, round(seconds * CONTROL_HZ))
    for k in range(1, n + 1):
        s = ik.smoothstep(k / n)
        r = rot if rot_from is None else ik.slerp_matrix(rot_from, rot, s)
        sag.to(start + s * (np.asarray(target, float) - start), r)
        yield


def _seeds(q_now) -> list:
    from yam_arena.constants import READY

    out = [np.asarray(q_now, float).copy(), np.array(READY, float)]
    for q1 in (0.8, 1.3, -0.8, -1.3, 0.0):
        for q5 in (-1.0, 0.0, 1.0):
            s = np.array(READY, float)
            s[0], s[4] = q1, q5
            out.append(s)
    for q6 in (-2.0, -1.0, 1.0, 2.0):
        s = np.array(READY, float)
        s[5] = q6
        out.append(s)
    return out


def reach(hand, pos, rot, near=None) -> np.ndarray | None:
    """Joint angles that put the hand's tool point at ``pos`` with rotation ``rot``: of the solutions found from a
    spread of starting poses, the one nearest ``near`` (default: where the hand is). None if there is none."""
    from yam_arena import ik

    near = hand.q if near is None else np.asarray(near, float)
    best = None
    for seed in _seeds(near):
        q, pe, re = ik.solve(pos, ik.matrix_to_quat_xyzw(rot), seed, base_pos=hand.base, iters=400)
        if pe > 0.0005 or re > math.radians(0.3):
            continue
        cost = float(np.abs(q - near).max())
        if best is None or cost < best[1]:
            best = (q, cost)
    return None if best is None else best[0]


def down(yaw_deg: float) -> np.ndarray:
    """A top-down hand's rotation, its closing axis ``yaw_deg`` degrees round from x."""
    a = math.radians(yaw_deg)
    return frame(DOWN, (math.cos(a), math.sin(a), 0.0))


def rz(deg: float) -> np.ndarray:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def axis_turn(axis, deg: float) -> np.ndarray:
    """Rotation by ``deg`` degrees about ``axis``."""
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    k = np.array([[0.0, -a[2], a[1]], [a[2], 0.0, -a[0]], [-a[1], a[0], 0.0]])
    t = math.radians(deg)
    return np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * (k @ k)


def need(q, what: str):
    if q is None:
        raise RuntimeError(f"out of reach: {what}")
    return q


def plan(T, mode: str = "full") -> dict:
    """The demo's fixed targets, from the task file's layout (world, m)."""
    K = T.K
    op, _ = T.outlet_pose()
    joint = op - np.array([0.0, 0.0, K.WEB / 2])                 # the middle of the made-up joint
    ep, _ = T.elbow_start()
    face = np.array([ep[0], ep[1], T.TOP + T.ELBOW_FACE])        # the elbow's upper face in the rack
    gp, _ = T.gasket_start()
    cs = T.clamp_start()
    t = math.acos(1.0 - HOLD_X / K.ELBOW_R)
    hold = K.bend_point(t)                                        # where on the elbow the left hand holds it (Elbow frame)
    seat = op - np.array([0.0, 0.0, K.WEB]) - (np.array([0.0, 0.0, E_LOW]) if mode == "low" else 0.0)
    off = np.array([G_OFF, 0.0, 0.0]) if mode == "offgasket" else np.zeros(3)
    held = np.asarray(cs[T.HELD][0], float)
    grip = np.array([0.0, -GRIP_R, 0.0])
    roll = 90.0 + math.degrees(t)                                 # the left hand's roll: its pads along the bend's slope
    tangent = np.array([math.sin(t), 0.0, -math.cos(t)])          # the tube's direction where it is held
    l_rot = level((0.0, -1.0, 0.0), roll)
    settle = np.array([E_SETTLE[0], E_SETTLE[1], 0.0])
    return {"joint": joint, "elbow_roll": roll, "elbow_rot": l_rot,
            "gasket": {"take": np.array([gp[0], gp[1], T.TOP + T.PEG_H + K.WEB / 2 + PINCH_UP]),
                       "on": face + off + np.array([0.0, 0.0, K.WEB / 2 + PINCH_UP])},
            "elbow": {"take": face + hold, "seat": seat + hold + settle,
                      "rim": seat + np.array([K.ELBOW_A - K.RIM_T / 2, 0.0, -(K.ELBOW_A + K.FLANGE_R)])},
            "clamp": {"take": held + grip, "seat": joint + grip}}


def script(T, left, right, mode: str = "full", idle_s: float = 150.0, upto: str = "nut"):
    """The demo as a generator: one yield per control step."""
    from yam_arena.constants import READY

    K = T.K
    if mode == "still":
        yield from wait(idle_s)
        return
    p = plan(T, mode)
    ready = np.array(READY, float)
    joint = p["joint"]
    X, Y = np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0])
    r_down, l_rot = down(0.0), p["elbow_rot"]
    r_left, r_side, r_fwd = level(Y), level(Y, 90.0), level(X)

    # 1. The gasket: off its peg by its rim, onto the elbow's upper face.
    if mode != "nogasket":
        g = p["gasket"]
        high = g["on"][2] + G_OVER
        up0, up1 = np.array([g["take"][0], g["take"][1], high]), np.array([g["on"][0], g["on"][1], high])
        yield from right.move_joints(need(reach(right, up0, r_down), "above the gasket"), 2.5, grip=gap(G_OPEN))
        rs = Sag(right)
        yield from glide(rs, g["take"], 2.0, r_down)
        yield from glide(rs, g["take"], 0.4, r_down)
        yield from right.set_grip(gap(G_HOLD), 0.6)
        yield from wait(0.3)
        yield from glide(rs, up0, 1.5, r_down)
        yield from glide(rs, up1, 2.0, r_down)
        yield from glide(rs, up1, 0.4, r_down)
        yield from glide(rs, g["on"] + G_DROP * UP, 2.0, r_down)
        yield from glide(rs, g["on"] + G_DROP * UP, 0.4, r_down)
        yield from right.set_grip(gap(G_OPEN), 0.5)
        yield from wait(0.3)
        yield from glide(rs, up1, 1.2, r_down)
    yield from right.move_joints(ready, 2.0, grip=gap(C_OPEN))
    if upto == "gasket":
        return

    # 2. The elbow: the left hand takes its level leg, lifts it out of the rack, carries it under the outlet and
    #    raises it until the gasket meets the outlet's face.
    e = p["elbow"]
    take, seat = e["take"], e["seat"]
    yield from left.move_joints(need(reach(left, take - E_LEAD * l_rot[:, 2], l_rot), "beside the elbow"), 3.0, grip=gap(E_OPEN))
    ls = Sag(left)
    yield from glide(ls, take, 2.0, l_rot)
    yield from glide(ls, take, 0.4, l_rot)
    yield from left.set_grip(gap(E_HOLD), 0.6)
    yield from wait(0.3)
    yield from glide(ls, take + E_FREE * UP, 1.5, l_rot)
    yield from glide(ls, take + E_FREE * UP, 1.0, l_rot)       # until the hand has taken up the elbow's weight
    yield from glide(ls, take + E_FREE * UP + E_ASIDE * X, 1.2, l_rot)
    under = seat - E_UNDER * UP                       # it travels low, so that the wrist passes under the outlet
    yield from glide(ls, np.array([under[0], under[1], take[2] + E_FREE]), 3.5, l_rot)
    yield from glide(ls, under, 2.0, l_rot)
    yield from glide(ls, under, 0.5, l_rot)
    yield from glide(ls, seat, 2.0, l_rot)
    ls.frozen = True                                  # from here the hand pushes up: its error is the push
    yield from glide(ls, seat + E_PUSH * UP, 0.6, l_rot)
    if mode == "nohold":
        yield from left.set_grip(gap(E_OPEN), 0.5)
        ls.frozen = False
        yield from glide(ls, seat - E_LEAD * l_rot[:, 2], 1.5, l_rot)
        yield from left.move_joints(ready, 2.0)
    if upto == "elbow":
        yield from wait(2.0)
        return

    # 3. The clamp: the right hand slides onto the held half's ring from the robot's side, lifts the clamp level with
    #    the joint, brings it to the joint's right and slides that half onto the two flanges.
    c = p["clamp"]
    c_take, c_seat = c["take"], c["seat"]
    yield from right.move_joints(need(reach(right, c_take - C_LEAD * X, r_left), "beside the clamp"), 3.0, grip=gap(C_OPEN))
    rs = Sag(right)
    yield from glide(rs, c_take, 1.8, r_left)
    yield from glide(rs, c_take, 0.4, r_left)
    yield from right.set_grip(gap(C_HOLD), 0.6)
    yield from wait(0.3)
    lifted = np.array([c_take[0], c_take[1], c_seat[2]])
    pre = c_seat - PRE * Y
    yield from glide(rs, lifted, 2.5, r_left)
    yield from glide(rs, lifted, 0.8, r_left)
    yield from glide(rs, np.array([pre[0], c_take[1], pre[2]]), 3.0, r_left)
    yield from glide(rs, pre, 0.8, r_left)
    yield from glide(rs, pre, 0.5, r_left)
    yield from glide(rs, c_seat, 3.0, r_left)
    rs.frozen = True
    yield from glide(rs, c_seat + C_PUSH * Y, 0.5, r_left)
    # The right hand keeps hold of the half it has put on, which now carries the elbow, while the left hand lets go of
    # the bend (its palm stands only 11 mm below the clamp, in the other half's way) ...
    if mode != "nohold":
        ls.frozen = False                             # the elbow's weight leaves the hand as it opens: let it settle
        yield from glide(ls, seat, 0.8, l_rot)
        yield from together(left.set_grip(gap(E_OPEN), 1.0), glide(ls, seat, 1.4, l_rot))
        yield from glide(ls, seat - E_DOWN * UP, 0.8, l_rot)
        out = seat - E_DOWN * UP - E_OUT * l_rot[:, 2]
        yield from glide(ls, out, 1.5, l_rot)
        # ... and props the elbow up from underneath: its shut fingers under the rim of the elbow's lower flange
        l_flat = level(-Y, 180.0)
        rim = e["rim"]                                # the lowest point of that rim, with the elbow on the joint
        low = np.array([rim[0], out[1], rim[2] - FINGER_HALF - PROP_UNDER])
        yield from together(glide(ls, np.array([out[0], out[1], low[2]]), 1.5, l_flat, rot_from=l_rot), left.set_grip(0.0, 1.0))
        yield from glide(ls, low, 1.0, l_flat)
        yield from glide(ls, np.array([rim[0], rim[1], low[2]]), 1.5, l_flat)
        yield from glide(ls, rim - FINGER_HALF * UP, 1.2, l_flat)
        ls.frozen = True
        yield from glide(ls, rim + (PROP_PUSH - FINGER_HALF) * UP, 0.8, l_flat)
    # ... then the right hand lets go of the clamp.
    rs.frozen = False                                 # the clamp's weight leaves the hand as it opens: let it settle
    yield from together(right.set_grip(gap(C_OPEN), 0.8), glide(rs, c_seat + C_PUSH * Y, 1.0, r_left))
    back = joint - C_BACK * Y
    yield from glide(rs, back, 1.5, r_left)
    if upto == "seat":
        yield from wait(2.0)
        return

    # 4. Fingers shut and side by side, round the back of the joint, and the swing half swept toward the robot.
    yield from together(glide(rs, back, 1.5, r_side, rot_from=r_left), right.set_grip(0.0, 1.0))
    yield from glide(rs, back + BEHIND * X, 2.0, r_side)
    yield from glide(rs, joint + BEHIND * X + SW_Y * Y, 2.0, r_side)
    yield from glide(rs, joint + BEHIND * X + SW_Y * Y, 0.4, r_side)
    yield from glide(rs, joint + SW_END * X + SW_Y * Y, 4.0, r_side)
    yield from glide(rs, joint + SW_END * X + SW_Y * Y, 0.6, r_side)
    yield from glide(rs, joint + BEHIND * X + SW_Y * Y, 1.5, r_side)
    yield from glide(rs, back + BEHIND * X, 2.0, r_side)
    turn = joint + TURN_AT[0] * X + TURN_AT[1] * Y
    yield from glide(rs, turn, 2.5, r_side)
    if upto == "sweep":
        yield from wait(2.0)
        return

    # 5. The wing nut, end on, by the tips of its wings (they lie level): the hand stays in line with the bolt, draws
    #    the swing half shut with the bolt held out past the other lug, then swings the bolt into the slot.
    def on_nut(open_deg, out_deg, along, roll):
        """The hand's place and rotation on the nut: in line with the bolt, the pads on the wings' tips."""
        bp, bq = K.bolt_pose(*K.swing_pose(joint, (0.0, 0.0, 0.0, 1.0), open_deg), out_deg)
        along_bolt = K._rotation(bq)[:, 0]
        return np.asarray(bp, float) + along_bolt * (along + K.WING_AT + TIP_BACK), level(-along_bolt, roll)

    out_at = lambda open_deg: max(0.0, min(OUT_HIGH, POINT_MAX - open_deg))   # noqa: E731
    s = K.S_START
    w0, w_rot = on_nut(SWEPT, T.OUT0, s, 90.0)
    lead = -NUT_LEAD * w_rot[:, 2]
    yield from together(glide(rs, turn, 2.0, w_rot, rot_from=r_side), right.set_grip(gap(W_OPEN), 1.0))
    yield from glide(rs, w0 + lead, 2.5, w_rot)
    yield from glide(rs, w0, 1.5, w_rot)
    yield from glide(rs, w0, 0.4, w_rot)
    yield from right.set_grip(gap(W_HOLD), 0.6)
    yield from wait(0.3)
    rs.frozen = True
    n = round(1.5 * CONTROL_HZ)
    for k in range(1, n + 1):                         # the bolt swung further out first, where the swing half stands
        rs.to(*on_nut(SWEPT, T.OUT0 + (out_at(SWEPT) - T.OUT0) * k / n, s, 90.0))
        yield
    n = round(4.0 * CONTROL_HZ)
    for k in range(1, n + 1):
        open_deg = SWEPT * (1.0 - k / n)
        rs.to(*on_nut(open_deg, out_at(open_deg), s, 90.0))
        yield
    yield from wait(0.3)
    n = round(3.5 * CONTROL_HZ)
    for k in range(1, n + 1):
        rs.to(*on_nut(0.0, out_at(0.0) * (1.0 - k / n), s, 90.0))
        yield
    yield from wait(0.4)

    # 6. The wing nut turned: a quarter turn in the same hold, then half a turn at a time.
    roll, bites = 90.0, ([] if mode == "loose" or upto == "bolt" else [90.0] + [BITE_DEG] * BITES)
    for bite in bites:
        if roll == 0.0:
            yield from right.set_grip(gap(W_HOLD), 0.5)
            yield from wait(0.2)
            rs.frozen = True
        n = round(bite / TURN_RATE * CONTROL_HZ)
        s1 = max(K.SEAT_S, s - K.PITCH * bite / 360.0)
        for k in range(1, n + 1):
            rs.to(*on_nut(0.0, 0.0, s + (s1 - s) * k / n, roll + bite * k / n))
            yield
        s, roll = s1, roll + bite
        yield from wait(0.2)
        yield from right.set_grip(gap(N_OPEN), 0.5)
        yield from wait(0.2)
        rs.frozen = False
        n = round(roll / TURN_RATE * CONTROL_HZ)
        for k in range(1, n + 1):                      # back round the wings with the fingers apart
            rs.to(*on_nut(0.0, 0.0, s, roll * (1.0 - k / n)))
            yield
        roll = 0.0
    if not bites:
        yield from right.set_grip(gap(N_OPEN), 0.5)
        yield from wait(0.2)
        rs.frozen = False
    end, end_rot = on_nut(0.0, 0.0, s, roll)
    yield from glide(rs, end - W_LEAD * end_rot[:, 2], 1.2, end_rot)
    if upto == "bolt":
        yield from wait(2.0)
        return
    yield from right.move_joints(ready, 2.5)
    if mode != "nohold":
        ls.frozen = False
        ls.want = None
        yield from glide(ls, np.array([rim[0], rim[1], low[2]]), 1.2, l_flat)
        yield from glide(ls, low, 1.5, l_flat)
        yield from left.move_joints(ready, 3.0)
    yield from wait(1.0)


def _write_mp4(frames, path: Path) -> None:
    import imageio

    with imageio.get_writer(path, fps=CONTROL_HZ, codec="libx264", quality=8, macro_block_size=None,
                            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"]) as w:
        for f in frames:
            w.append_data(f)



def run(task_path: str, out_dir: str, max_steps: int = 3000, record: bool = True, window: bool = False,
        hold_s: float = 2.5, mode: str = "full", every: int = 5, cam: tuple = (320, 176), upto: str = "nut") -> dict:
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
    obs = emb.reset(Scene(id="clamp-demo", instruction=T.INSTRUCTION))
    left, right = Hand("left", station.BASES["left"]), Hand("right", station.BASES["right"])
    gen = script(T, left, right, mode, idle_s=max_steps / CONTROL_HZ, upto=upto)
    frames: dict[str, list] = {}
    trace = []
    names = [T.OUTLET, *T.LOOSE]

    def snap_frames(o) -> None:
        if record:
            for name, img in o.images.items():
                frames.setdefault(name, []).append(np.asarray(img))

    def states():
        from yam_arena.scene import object_states   # importable only once the simulator has started

        return object_states(emb._env, names)

    offset: dict = {}

    def measure() -> None:
        from clampkit import finger_frames, finger_points

        TOOL["left"], TOOL["right"] = (np.asarray(p, float) for p in finger_points(emb._env))
        for h, rot in zip((left, right), finger_frames(emb._env)):
            if h.name not in offset:                  # the measured frame against the commanded one, hands unloaded at the start
                offset[h.name] = np.asarray(rot, float).T @ h.rot
            TOOLR[h.name] = np.asarray(rot, float) @ offset[h.name]

    def hands() -> dict:
        from clampkit import _np

        out_ = {}
        for h in (left, right):
            robot = emb._env.unwrapped.scene[f"{h.name}_robot"]
            q, jn = _np(robot.data.joint_pos)[0], list(robot.joint_names)
            out_[h.name] = {"tool_mm": [round(1000 * float(v), 1) for v in TOOL[h.name] - [0.0, 0.0, T.TOP]],
                            "want_mm": [round(1000 * float(v), 1) for v in h.pos - [0.0, 0.0, T.TOP]],
                            "gap_mm": round(1000 * sum(abs(float(q[jn.index(j)])) for j in ("joint7", "joint8")), 1),
                            "off_deg": round(math.degrees(float(np.linalg.norm(rotvec(h.rot @ TOOLR[h.name].T)))), 2)}
        return out_

    def places(st) -> dict:
        mm = lambda v: [round(1000 * float(x), 1) for x in np.asarray(v, float) - [0.0, 0.0, T.TOP]]   # noqa: E731
        return {n: mm(st[n].pos) + [round(float(v), 4) for v in st[n].quat_xyzw] for n in T.LOOSE}

    snap_frames(obs)
    measure()
    start = {"task": T.report(states()), "places": places(states()),
             "frames_apart_deg": {k: round(math.degrees(float(np.linalg.norm(rotvec(v)))), 2) for k, v in offset.items()}}
    steps, ended, success, info, failed = 0, None, False, {}, None
    while steps < max_steps:
        try:
            next(gen)
        except StopIteration:
            ended = steps if ended is None else ended
        except RuntimeError as err:
            failed, ended = str(err), steps if ended is None else ended
            gen = iter(())
        res = emb.step(Action(data=pack(left.cmd, right.cmd)))
        steps += 1
        measure()
        info = res.info
        snap_frames(res.observation)
        if steps % every == 0:
            st = states()
            trace.append({"step": steps, "score": info.get("score"), "task": T.report(st), "hands": hands(), "places": places(st)})
        if steps % 40 == 0 and trace:
            t = trace[-1]
            print(f"step {steps} score {t['score']} {t['task']} L {t['hands']['left']} R {t['hands']['right']} {t['places']}", flush=True)
        if res.terminated:
            success = res.termination_reason == "success"
            break
        if ended is not None and steps - ended >= hold_s * CONTROL_HZ:
            break
    result = {"lot": T.LOT, "mode": mode, "upto": upto, "task_score": 1.0 if success else float(info.get("score", 0.0) or 0.0),
              "success": success, "steps": steps, "script_steps": ended, "failed": failed,
              "worst_ik": {h.name: {"mm": round(h.worst_mm, 2), "deg": round(h.worst_deg, 2)} for h in (left, right)},
              "start": start, "end": {"task": T.report(states()), "places": places(states())}, "trace": trace}
    if record:
        import imageio

        for name, fs in frames.items():
            _write_mp4(fs, out / f"demo_{name}.mp4")
        top = next((c for c in frames if "top" in c), next(iter(frames), None))
        if top:
            imageio.imwrite(out / "setup.png", frames[top][0])
    (out / "result.json").write_text(json.dumps(result, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(json.dumps({k: v for k, v in result.items() if k != "trace"}, default=lambda o: o.item() if hasattr(o, "item") else str(o)), flush=True)
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("task")
    ap.add_argument("out")
    ap.add_argument("--max-steps", type=int, default=3000)
    ap.add_argument("--window", action="store_true", help="show the Isaac Sim window on the instance's desktop")
    ap.add_argument("--no-record", action="store_true")
    ap.add_argument("--mode", default="full", choices=("full", "nogasket", "offgasket", "low", "nohold", "loose", "still"))
    ap.add_argument("--upto", default="nut", choices=("gasket", "elbow", "seat", "sweep", "bolt", "nut"), help="stop after this step")
    ap.add_argument("--trace-every", type=int, default=5, help="steps between entries of the trace in result.json")
    ap.add_argument("--cam", default="320x176", help="recorded frame size, e.g. 640x352")
    ap.add_argument("--hold", type=float, default=2.5, help="seconds to go on after the script ends")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.task).resolve().parent))
    run(a.task, a.out, a.max_steps, record=not a.no_record, window=a.window, mode=a.mode, every=a.trace_every,
        cam=tuple(int(v) for v in a.cam.split("x")), hold_s=a.hold, upto=a.upto)
