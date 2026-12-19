"""clecokit: plier-operated temporary sheet-metal fasteners for yam_arena task files: the fasteners, the pliers that
set them, two drilled aluminium strips on a bench block, a block the fasteners stand in, and a stand for the pliers.

    import pathlib, sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import clecokit as K

A fastener is four rigid parts, and nothing in it is switched by a rule:

- :class:`Barrel`: the brass body with its flange, and the steel spreader bar that sticks out of its nose. ``pos`` is
  the middle of the nose; z runs up the fastener; the prongs spread along x.
- :class:`Stem`: the plunger and the carrier the prongs hang from. It slides in the barrel against the spring; with
  the plunger out it has the barrel's frame, and pressing it moves it along the barrel's -z.
- :class:`Prong` (two): hinged on the stem inside the barrel and sprung toward each other. The spreader bar lies
  between them: with the plunger out their thick ends sit on the bar and are held apart; pressed, the ends pass the
  bar's end and close, and the fastener goes through a hole. Let go, the spring draws them back over the bar, which
  wedges them apart behind the sheets by contact.

The pliers are two levers on a pivot pin (:class:`Lever`): the ``fork`` lever carries the fork that goes under the
barrel's flange and the upper handle; the ``pad`` lever carries the pad that presses the plunger and the lower handle.
Both have the same frame: the pin's middle, x toward the jaws, z up when the pliers are on edge, y along the pin. A
spring opens them.

Every shape is built from numbers in NumPy when the task file is read, so the same numbers serve the scene, the
scoring and the offline checks. Isaac Sim is reached only when the scene is built. The structure follows the kits of
tasks already in this repository (Box subclasses so the loader accepts the parts, custom spawners, hooks installed
through ``sys.meta_path``, passive joints authored afresh at every reset).
"""

from __future__ import annotations

import importlib.abc
import importlib.util
import math
import sys
from dataclasses import dataclass, field

import numpy as np
from yam_arena.task_file import Box, ObjectState

MM = 0.001
IN = 0.0254
LB = 4.4482216

# -- the fastener (3/16 in, plier operated). Sourced: the 3/16 in size and its #10 drill, the 12 to 25 lb clamping
# force. Every length below is an estimate from a photograph; no maker's drawing was found. ---------------------------
HOLE_D = 0.1935 * IN               # a #10 drill: 4.91 mm
BODY_R = 4.95 * MM                 # the barrel is 9.9 mm across
BORE_R = 2.7 * MM                  # the hole the prongs run in
L_LOW = 29.7 * MM                  # nose to the flange's underside
FLANGE_T = 1.2 * MM
FLANGE_R = 6.75 * MM               # the flange is 13.5 mm across
L_UP = 8.9 * MM                    # flange to the barrel's top
BODY_TOP = L_LOW + FLANGE_T + L_UP
PLUNGER_R = 3.25 * MM
PLUNGER_OUT = 14.8 * MM            # the plunger stands this far out of the barrel
PLUNGER_TOP = BODY_TOP + PLUNGER_OUT
TRAVEL = 13.0 * MM                 # how far the plunger can be pressed
BAR_HALF = 1.0 * MM                # the spreader bar is 2 mm thick ...
BAR_WIDE = 3.0 * MM                # ... 3 mm wide
BAR_END = 6.5 * MM                 # ... and ends this far below the nose (its end is round)
BAR_UP = 6.0 * MM                  # ... and runs this far up inside the barrel
HINGE = (1.975 * MM, 26.0 * MM)    # a prong's hinge on the stem: out from the axis, above the nose (plunger out)
PRONG_L = 30.0 * MM                # hinge to tip: with the plunger out the tips are 4 mm below the nose
NECK = (1.8 * MM, 2.15 * MM, 1.0 * MM)     # a prong's neck: inner face, outer face (from the axis, spread), half width
STEP_UP = 3.5 * MM                 # the step that bears on the far side of the sheets is this far above the tip
STEP = (1.2 * MM, 3.25 * MM, 0.9 * MM)     # the stepped end: inner face, outer face (spread), half width
BULGE_R = 1.0 * MM                 # the end's inner bulge, which rides on the bar
BULGE_UP = 2.2 * MM                # ... its middle above the tip
CLOSE = math.degrees(BAR_HALF / (PRONG_L - BULGE_UP))     # a prong swings in this far when its end leaves the bar: 2.06 deg
SPRING = (12 * LB, 25 * LB)        # the spring: 53 N with the plunger out, 111 N fully pressed (the listed 12 to 25 lb)
SPRING_K = (SPRING[1] - SPRING[0]) / TRAVEL
SPRING_DAMP = 6.0                  # N s/m (an estimate)
PRONG_K = 0.008                    # N m/deg: the prongs' own spring toward each other (an estimate: about 1 N at the tip)
BARREL_MASS, STEM_MASS, PRONG_MASS = 0.008, 0.004, 0.0005  # kg (estimates): 13 g a fastener
# Solver aid: the fastener's parts are given these bodies (kg), and a steady upward force carries the difference in
# weight, so that each weighs what it should. With gram bodies the spring's 50 to 110 N pulled the prongs' hinges apart.
BARREL_BODY, STEM_BODY, PRONG_BODY = 0.060, 0.040, 0.020

# -- the pliers. Sourced: 238 to 281 g and 190 mm overall (retail listings), a spring that opens them (one maker's
# listing). The shape is an estimate from a photograph. -----------------------------------------------------------------
AXIS_X = 39.3 * MM                 # the fastener's axis in the jaws, from the pivot pin
FORK_T = 4.0 * MM                  # the fork's thickness; its top is 2 mm above the pin
FORK_GAP = 11.0 * MM               # between its tines
FORK_OUT = 9.25 * MM               # its tines' outer faces, from the middle
PAD_R = 46.0 * MM                  # the pad's face from the pin
PAD_OPEN = math.degrees(math.asin((FORK_T / 2 + L_UP + FLANGE_T + PLUNGER_OUT + 3.0 * MM) / PAD_R))   # 40.5 deg up, jaws open
PAD_CAP = 4.0 * MM                 # the pad is a round bar of this radius across the jaws
HANDLE = (12 * MM, 10 * MM)        # the handles are flat bars in vinyl sleeves: width along the pin, height
HANDLE_R = HANDLE[1] / 2
HANDLE_FORK = ((-26 * MM, 5 * MM), (-150 * MM, 45.9 * MM))      # the upper handle's middle line (x, z): rising 0.33
HANDLE_PAD = ((-26 * MM, -5 * MM), (-150 * MM, -23.6 * MM))     # the lower handle's, with the jaws open: falling 0.15
JAW_RANGE = (0.0, 30.0)            # degrees the pad lever can be squeezed from open
OPEN_K = 0.0115                    # N m/deg ...
OPEN_AT = -150.0                   # ... toward this angle: the spring opens the handles with about 15 N, 120 mm from the pin
LEVER_MASS = 0.130                 # kg each: 260 g together

# -- the work ------------------------------------------------------------------------------------------------------------
STRIP = (0.150, 0.040, 1.6 * MM)   # each strip (0.063 in sheet)
STRIP_MASS = 2780.0 * STRIP[0] * STRIP[1] * STRIP[2]            # aluminium: 27 g
HOLE_PITCH = 0.050                 # between the two holes, along the strip
WINDOW = 11.0 * MM                 # each hole is built in a square window of this side ...
HOLE_SIDES = 8                     # ... as an eight-sided hole, 4.91 mm across flats
CHANNEL = 0.016                    # the bench has a channel this wide under the holes
SOCKET = (10.8 * MM, 12.0 * MM, 8.0 * MM, 20.0 * MM)    # the block's sockets: side, depth; the pocket below: side, depth

BRASS = (0.78, 0.60, 0.22)
STEEL = (0.74, 0.75, 0.77)
ALU = (0.80, 0.82, 0.84)
WOOD = (0.62, 0.47, 0.30)
VINYL = (0.10, 0.10, 0.11)
FRICTION = (0.35, 0.3)             # metal on metal (estimates)
SLICK = (0.15, 0.12)               # the pad on the plunger, the prongs on the bar
GRIPPY = (0.9, 0.8)                # the handles' vinyl sleeves on the gripper pads
PAD_PATCH = 0.006                  # radius of the patch over which a rubber gripper pad meets a handle (an estimate)
PALM_BACK = 0.065
FINGER_THICK = 0.012


# -- small maths --------------------------------------------------------------------------------------------------------

def _rotation(q) -> np.ndarray:
    x, y, z, w = (float(v) for v in q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def _quat(rot) -> tuple:
    m = np.asarray(rot, float)
    tr = m[0, 0] + m[1, 1] + m[2, 2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        q = ((m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, 0.25 * s)
    else:
        i = int(np.argmax([m[0, 0], m[1, 1], m[2, 2]]))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(max(1e-12, 1.0 + m[i, i] - m[j, j] - m[k, k])) * 2
        q = [0.0, 0.0, 0.0, (m[k, j] - m[j, k]) / s]
        q[i], q[j], q[k] = 0.25 * s, (m[j, i] + m[i, j]) / s, (m[k, i] + m[i, k]) / s
    return tuple(float(v) for v in q)


def _rz(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _ry(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def turn_z(angle: float) -> tuple:
    """Quaternion (xyzw) of a turn of ``angle`` rad about the vertical."""
    return (0.0, 0.0, math.sin(angle / 2), math.cos(angle / 2))


def place(pos, quat, local) -> np.ndarray:
    """A point given in a part's own frame, in the world."""
    return np.asarray(pos, float) + _rotation(quat) @ np.asarray(local, float)


def to_local(point, pos, quat) -> np.ndarray:
    return _rotation(quat).T @ (np.asarray(point, float) - np.asarray(pos, float))


def segment_distance(p, a, b) -> float:
    p, a, b = (np.asarray(v, float) for v in (p, a, b))
    ab = b - a
    t = float(np.clip((p - a) @ ab / max(float(ab @ ab), 1e-12), 0.0, 1.0))
    return float(np.linalg.norm(p - (a + t * ab)))


def _rx(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])


def _obb(points, centre, rot, size) -> np.ndarray:
    """Signed distance from each point to a box of ``size`` at ``centre`` with its edges along the columns of ``rot``."""
    q = np.abs((np.asarray(points, float).reshape(-1, 3) - centre) @ rot) - np.asarray(size, float) / 2
    return np.linalg.norm(np.maximum(q, 0.0), axis=1) + np.minimum(q.max(axis=1), 0.0)




def _circle_bars(r_in: float, r_out: float, z0: float, z1: float, sides: int, look: str, centre=(0.0, 0.0)) -> list:
    """A ring as ``sides`` overlapping bars, their inner faces tangent to the circle of radius ``r_in``."""
    out = []
    wide = 2 * r_out * math.tan(math.pi / sides)
    for k in range(sides):
        a = 2 * math.pi * k / sides
        rc = (r_in + r_out) / 2
        out.append(("bar", np.array([centre[0] + rc * math.cos(a), centre[1] + rc * math.sin(a), (z0 + z1) / 2]), _rz(a),
                    np.array([r_out - r_in, wide, z1 - z0]), look))
    return out


def _slab(x0, x1, y0, y1, z0, z1, look) -> tuple:
    return ("bar", np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]), np.eye(3), np.array([x1 - x0, y1 - y0, z1 - z0]), look)


def plate_with_windows(x0, x1, y0, y1, z0, z1, xs, cy, side, look) -> list:
    """A slab with square windows of ``side`` centred at (x, cy) for x in ``xs``."""
    h = side / 2
    out = [_slab(x0, x1, y0, cy - h, z0, z1, look), _slab(x0, x1, cy + h, y1, z0, z1, look)]
    edge = x0
    for x in sorted(xs):
        out.append(_slab(edge, x - h, cy - h, cy + h, z0, z1, look))
        edge = x + h
    out.append(_slab(edge, x1, cy - h, cy + h, z0, z1, look))
    return [p for p in out if p[3][0] > 1e-6 and p[3][1] > 1e-6]


def hole_xs() -> tuple:
    """The two holes, along a strip from its middle."""
    return (-HOLE_PITCH / 2, HOLE_PITCH / 2)


def strip_pieces(z0: float = -STRIP[2] / 2, look: str = "alu") -> list:
    """A drilled strip in its own frame (its middle; x along it; z up): a slab with two eight-sided holes."""
    z1 = z0 + STRIP[2]
    out = plate_with_windows(-STRIP[0] / 2, STRIP[0] / 2, -STRIP[1] / 2, STRIP[1] / 2, z0, z1, hole_xs(), 0.0, WINDOW, look)
    for x in hole_xs():
        out += _circle_bars(HOLE_D / 2, WINDOW / 2 + 0.0005, z0, z1, HOLE_SIDES, look, centre=(x, 0.0))
    return out


def bench_pieces(height: float) -> list:
    """The bench block with the lower strip fixed on it, in the lower strip's frame (the middle of its top face; x
    along it). ``height``: the strip's top face above the table. A channel runs under the holes."""
    out = strip_pieces(-STRIP[2], "alu")
    z0, z1 = -height, -STRIP[2]
    for s in (-1, 1):
        out.append(_slab(-STRIP[0] / 2 - 0.005, STRIP[0] / 2 + 0.005, s * CHANNEL / 2 if s > 0 else -0.035, 0.035 if s > 0 else -CHANNEL / 2, z0, z1, "wood"))
    return out


def rack_pieces(height: float, xs) -> list:
    """The block the fasteners stand in, in its own frame (the middle of its top face). A socket for each x in ``xs``."""
    side, depth, pocket, deeper = SOCKET
    out = plate_with_windows(min(xs) - 0.02, max(xs) + 0.02, -0.02, 0.02, -depth, 0.0, xs, 0.0, side, "wood")
    out += plate_with_windows(min(xs) - 0.02, max(xs) + 0.02, -0.02, 0.02, -depth - deeper, -depth, xs, 0.0, pocket, "wood")
    out.append(_slab(min(xs) - 0.02, max(xs) + 0.02, -0.02, 0.02, -height, -depth - deeper, "wood"))
    return out


def stand_pieces(height: float) -> list:
    """The pliers' stand in the pliers' frame as they rest on it (the pivot pin, ``height`` above the table): a
    slotted block the pliers' head sits in, and a post the lower handle rests on."""
    floor, wall = -8.3 * MM, 3.9 * MM
    out = [_slab(-10 * MM, 18 * MM, -0.02, 0.02, -height, floor, "wood"),
           _slab(-10 * MM, 18 * MM, wall, 0.02, floor, 2 * MM, "wood"), _slab(-10 * MM, 18 * MM, -0.02, -wall, floor, 2 * MM, "wood")]
    x = -60 * MM
    zl = HANDLE_PAD[0][1] + (x - HANDLE_PAD[0][0]) * (HANDLE_PAD[1][1] - HANDLE_PAD[0][1]) / (HANDLE_PAD[1][0] - HANDLE_PAD[0][0])
    out.append(_slab(-80 * MM, x, -0.01, 0.01, -height, zl - HANDLE_R * 1.02 - 0.3 * MM, "wood"))
    return out


def barrel_pieces() -> list:
    out = _circle_bars(BORE_R, BODY_R, 0.0, BODY_TOP, 8, "brass")
    out += _circle_bars(BODY_R - 0.0003, FLANGE_R, L_LOW, L_LOW + FLANGE_T, 8, "brass")
    out.append(_slab(-BAR_HALF, BAR_HALF, -BAR_WIDE / 2, BAR_WIDE / 2, -(BAR_END - BAR_HALF), BAR_UP, "steel"))
    out.append(("wire", np.array([0.0, -(BAR_WIDE / 2 - BAR_HALF), -(BAR_END - BAR_HALF)]), np.array([0.0, BAR_WIDE / 2 - BAR_HALF, -(BAR_END - BAR_HALF)]), BAR_HALF, "steel"))
    return out


def stem_pieces() -> list:
    ring = [[PLUNGER_R * math.cos(2 * math.pi * k / 8), PLUNGER_R * math.sin(2 * math.pi * k / 8)] for k in range(8)]
    pts = np.array([[x, y, z] for z in (BODY_TOP - 1.2 * MM, PLUNGER_TOP) for x, y in ring])
    return [("hull", pts, "steel")]


def prong_pieces(side: int) -> list:
    """A prong in its own frame: its hinge; z up the fastener; drawn spread (parallel to the axis). ``side``: +1 or -1,
    the side of the axis it is on."""
    hx = HINGE[0]
    tip = -PRONG_L
    out = [_slab(*sorted((side * (NECK[0] - hx), side * (NECK[1] - hx))), -NECK[2], NECK[2], tip + STEP_UP, 0.0, "steel"),
           _slab(*sorted((side * (STEP[0] - hx), side * (STEP[1] - hx))), -STEP[2], STEP[2], tip + 1.0 * MM, tip + STEP_UP, "steel")]
    bx = side * (BAR_HALF + BULGE_R - hx)
    half = 0.05 * MM
    out.append(("wire", np.array([bx, -half, tip + BULGE_UP]), np.array([bx, half, tip + BULGE_UP]), BULGE_R, "steel"))
    lx = side * (BAR_HALF + 0.95 * MM - hx)
    out.append(("wire", np.array([lx, -0.4 * MM, tip + 0.9 * MM]), np.array([lx, 0.4 * MM, tip + 0.9 * MM]), 0.9 * MM, "steel"))
    return out


def _flat(p, q) -> tuple:
    """A handle: a flat bar along the line from ``p`` to ``q`` (x, z), its wide faces up and down."""
    dx, dz = q[0] - p[0], q[1] - p[1]
    length = math.hypot(dx, dz)
    return ("bar", np.array([(p[0] + q[0]) / 2, 0.0, (p[1] + q[1]) / 2]), _ry(-math.atan2(dz, dx)), np.array([length, HANDLE[0], HANDLE[1]]), "vinyl")


def handle_face(which: str, x0: float, x1: float, squeezed_deg: float = 0.0) -> float:
    """The height above the pin (fork lever's frame) at which a level pad between ``x0`` and ``x1`` meets a handle's
    outer face: the upper handle's top, or the lower handle's underside."""
    sign = 1.0 if which == "fork" else -1.0
    zs = []
    for x in (x0, x1):
        slope = (handle_z(which, x + 1e-4, squeezed_deg) - handle_z(which, x - 1e-4, squeezed_deg)) / 2e-4
        zs.append(handle_z(which, x, squeezed_deg) + sign * HANDLE_R * math.sqrt(1.0 + slope * slope))
    return max(zs) if sign > 0 else min(zs)


def lever_pieces(which: str) -> list:
    """One lever of the pliers in the pliers' frame, the jaws open."""
    if which == "fork":
        out = [_slab(-26 * MM, 24 * MM, 0.3 * MM, 3.3 * MM, -8 * MM, 8 * MM, "steel"),
               _slab(22 * MM, 30 * MM, -3 * MM, 3.3 * MM, -FORK_T / 2, FORK_T / 2, "steel"),
               _slab(28 * MM, AXIS_X - FLANGE_R, -FORK_OUT, FORK_OUT, -FORK_T / 2, FORK_T / 2, "steel")]
        for s in (-1, 1):
            out.append(_slab(AXIS_X - FLANGE_R, AXIS_X + FLANGE_R, *sorted((s * FORK_GAP / 2, s * FORK_OUT)), -FORK_T / 2, FORK_T / 2, "steel"))
            y0 = s * (FORK_GAP / 2 + FORK_T / 2)
            out.append(("wire", np.array([AXIS_X + FLANGE_R, y0, 0.0]), np.array([AXIS_X + FLANGE_R + 4 * MM, y0 + s * 1.5 * MM, 0.0]), FORK_T / 2, "steel"))
        out.append(_flat(*HANDLE_FORK))
        return out
    a = math.radians(PAD_OPEN)
    px, pz = PAD_R * math.cos(a), PAD_R * math.sin(a)
    cx, cz = (PAD_R + PAD_CAP) * math.cos(a), (PAD_R + PAD_CAP) * math.sin(a)
    out = [_slab(-26 * MM, 10 * MM, -3.3 * MM, -0.3 * MM, -8 * MM, 8 * MM, "steel"),
           ("wire", np.array([4 * MM, -1.8 * MM, 5 * MM]), np.array([cx - 3 * MM, -1.8 * MM, cz + 1 * MM]), 3.5 * MM, "steel"),
           ("wire", np.array([cx, -4 * MM, cz]), np.array([cx, 4 * MM, cz]), PAD_CAP, "slick"),
           _flat(*HANDLE_PAD)]
    return out


def piece_points(pieces) -> np.ndarray:
    pts = []
    for p in pieces:
        if p[0] == "hull":
            pts.extend(np.asarray(p[1], float))
        elif p[0] == "bar":
            c, rot, size = np.asarray(p[1], float), np.asarray(p[2], float), np.asarray(p[3], float)
            pts.extend(c + rot @ (np.array([sx, sy, sz]) * size / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1))
        else:
            for e in (p[1], p[2]):
                pts.extend(np.asarray(e, float) + np.array(d) * p[3] for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))
    return np.array(pts)


# -- where the parts are, relative to each other (pure) ------------------------------------------------------------------

def stem_pose(barrel_pos, barrel_quat, pressed: float = 0.0) -> tuple:
    """The stem's pose with the plunger pressed ``pressed`` m."""
    return place(barrel_pos, barrel_quat, (0.0, 0.0, -pressed)), tuple(barrel_quat)


def stem_pressed(barrel_pos, barrel_quat, stem_pos) -> float:
    return float(-to_local(stem_pos, barrel_pos, barrel_quat)[2])


def prong_pose(stem_pos, stem_quat, side: int, closed_deg: float = 0.0) -> tuple:
    """A prong's pose: hinged on the stem, swung ``closed_deg`` toward the axis."""
    rot = _rotation(stem_quat) @ _ry(math.radians(side * closed_deg))
    return place(stem_pos, stem_quat, (side * HINGE[0], 0.0, HINGE[1])), _quat(rot)


def prong_closed(stem_quat, prong_quat, side: int) -> float:
    """How far a prong has swung toward the axis (degrees)."""
    rel = _rotation(stem_quat).T @ _rotation(prong_quat)
    return side * math.degrees(math.atan2(rel[0, 2], rel[2, 2]))


def prong_tip(prong_pos, prong_quat, side: int) -> np.ndarray:
    """The outer corner of a prong's step (the point that catches behind the sheets), in the world."""
    return place(prong_pos, prong_quat, (side * (STEP[1] - HINGE[0]), 0.0, -PRONG_L + STEP_UP))


def pad_pose(fork_pos, fork_quat, squeezed_deg: float = 0.0) -> tuple:
    """The pad lever's pose with the handles squeezed ``squeezed_deg`` from open."""
    return np.asarray(fork_pos, float), _quat(_rotation(fork_quat) @ _ry(math.radians(squeezed_deg)))


def jaw_squeezed(fork_quat, pad_quat) -> float:
    rel = _rotation(fork_quat).T @ _rotation(pad_quat)
    return math.degrees(math.atan2(rel[0, 2], rel[2, 2]))


def pad_height(squeezed_deg: float) -> float:
    """The pad's face above the pivot pin, in the fork lever's frame."""
    return PAD_R * math.sin(math.radians(PAD_OPEN - squeezed_deg))


def squeeze_for(pressed: float) -> float:
    """Degrees of squeeze that press a plunger ``pressed`` m with the fork under the fastener's flange."""
    top = FORK_T / 2 + FLANGE_T + L_UP + PLUNGER_OUT - pressed
    return PAD_OPEN - math.degrees(math.asin(top / PAD_R))


def handle_z(which: str, x: float, squeezed_deg: float = 0.0) -> float:
    """The height of a handle's middle line above the pin at ``x`` (fork lever's frame)."""
    (x0, z0), (x1, z1) = HANDLE_FORK if which == "fork" else HANDLE_PAD
    if which == "pad":
        a = math.radians(squeezed_deg)
        (x0, z0), (x1, z1) = ((px * math.cos(a) + pz * math.sin(a), -px * math.sin(a) + pz * math.cos(a)) for px, pz in ((x0, z0), (x1, z1)))
    return z0 + (x - x0) * (z1 - z0) / (x1 - x0)


def fit(barrel_pos, barrel_quat, stem_pos, tips, upper_pos, upper_quat, lower_pos, lower_quat) -> dict:
    """How a fastener sits in the lapped strips (pure). ``tips``: the two prongs' step corners (world). ``upper``: the
    loose strip's pose (its middle); ``lower``: the fixed strip's frame (the middle of its top face). Returns the
    nearest hole pair, how far the nose is from that hole's axis (mm), the nose's height above the upper strip's top
    face (mm), the fastener's tilt (deg), how far the plunger is pressed (mm), how far each step corner is below the
    lower strip's underside (mm, + is below) and outside the hole's edge (mm, + is outside), and the gap between the
    strips at that hole (mm)."""
    Rl = _rotation(lower_quat)
    nose = to_local(barrel_pos, lower_pos, lower_quat)
    k = int(np.argmin([abs(nose[0] - x) for x in hole_xs()]))
    hx = hole_xs()[k]
    up = to_local(place(lower_pos, lower_quat, (hx, 0.0, 0.0)), upper_pos, upper_quat)     # the lower hole, in the upper strip's frame
    axis = _rotation(barrel_quat)[:, 2]
    below, outside = [], []
    for t in tips:
        q = to_local(t, lower_pos, lower_quat)
        below.append(1000 * float(-STRIP[2] - q[2]))
        outside.append(1000 * float(math.hypot(q[0] - hx, q[1]) - HOLE_D / 2))
    top = place(upper_pos, upper_quat, (0.0, 0.0, STRIP[2] / 2))
    nose_up = float((np.asarray(barrel_pos, float) - top) @ _rotation(upper_quat)[:, 2])
    return {"hole": k, "off_mm": 1000 * float(math.hypot(nose[0] - hx, nose[1])), "nose_mm": 1000 * nose_up,
            "tilt_deg": math.degrees(math.acos(float(np.clip(axis @ Rl[:, 2], -1.0, 1.0)))),
            "pressed_mm": 1000 * stem_pressed(barrel_pos, barrel_quat, stem_pos), "below_mm": below, "outside_mm": outside,
            "gap_mm": 1000 * float(-up[2] - STRIP[2] / 2), "lap_mm": 1000 * float(math.hypot(up[0] - hole_xs()[k], up[1]))}


# -- the parts -----------------------------------------------------------------------------------------------------------

class _Part(Box):
    def _check(self) -> None:
        if not self.name.isidentifier():
            raise ValueError(f"object name {self.name!r} must be a Python identifier")


@dataclass(frozen=True)
class Bench(_Part):
    """The bench block with the lower strip on it. ``pos``: the middle of the strip's top face; ``height`` above the table."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = 5.0
    height: float = 0.10


@dataclass(frozen=True)
class Rack(_Part):
    """The block the fasteners stand in. ``pos``: the middle of its top face; ``xs``: its sockets, along its x."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = 5.0
    height: float = 0.10
    xs: tuple = (0.0,)


@dataclass(frozen=True)
class Stand(_Part):
    """The pliers' stand. ``pos``: where the pliers' pivot pin rests; ``height`` above the table."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = 5.0
    height: float = 0.10


@dataclass(frozen=True)
class Strip(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = STRIP_MASS


@dataclass(frozen=True)
class Barrel(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = BARREL_MASS


@dataclass(frozen=True)
class Stem(_Part):
    """The plunger and prong carrier of ``barrel``."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = STEM_MASS
    barrel: str = ""


@dataclass(frozen=True)
class Prong(_Part):
    """A prong hinged on ``stem``, on the ``side`` (+1 or -1) of the axis; it never touches ``mate``, the other prong."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = PRONG_MASS
    stem: str = ""
    side: int = 1
    mate: str = ""


@dataclass(frozen=True)
class Lever(_Part):
    """One lever of the pliers: ``which`` is ``fork`` or ``pad``; the pad lever names the ``fork`` lever it pivots on."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = LEVER_MASS
    which: str = "fork"
    fork: str = ""


def body_of(spec) -> float:
    """The mass the simulator's body is given (see BARREL_BODY)."""
    return {Barrel: BARREL_BODY, Stem: STEM_BODY, Prong: PRONG_BODY}.get(type(spec), float(spec.mass))


def pieces_of(spec) -> list:
    if isinstance(spec, Bench):
        return bench_pieces(float(spec.height))
    if isinstance(spec, Rack):
        return rack_pieces(float(spec.height), tuple(spec.xs))
    if isinstance(spec, Stand):
        return stand_pieces(float(spec.height))
    if isinstance(spec, Strip):
        return strip_pieces()
    if isinstance(spec, Barrel):
        return barrel_pieces()
    if isinstance(spec, Stem):
        return stem_pieces()
    if isinstance(spec, Prong):
        return prong_pieces(int(spec.side))
    return lever_pieces(spec.which)


@dataclass(frozen=True)
class KitState(ObjectState):
    """A kit object as the simulator has it; ``pos`` is its own origin (see each class)."""

    joints: dict = field(default_factory=dict)



# -- authoring helpers -----------------------------------------------------------------------------------------------

def _material(sim_utils, sf, df, combine="average"):
    try:
        return sim_utils.RigidBodyMaterialCfg(static_friction=sf, dynamic_friction=df, friction_combine_mode=combine)
    except TypeError:
        return sim_utils.RigidBodyMaterialCfg(static_friction=sf, dynamic_friction=df)



# -- authoring helpers -----------------------------------------------------------------------------------------------

def hull_faces(points: np.ndarray, eps: float = 1e-7) -> list:
    """The faces of the convex hull of ``points``: each a list of point indices, wound counter-clockwise seen from
    outside. Brute force over triples; coplanar triangles are merged into one polygon."""
    p = np.asarray(points, float)
    n = len(p)
    centre = p.mean(0)
    planes: dict = {}
    for i in range(n - 2):
        for j in range(i + 1, n - 1):
            e1 = p[j] - p[i]
            for k in range(j + 1, n):
                nrm = np.cross(e1, p[k] - p[i])
                size = float(np.linalg.norm(nrm))
                if size < 1e-14:
                    continue
                nrm = nrm / size
                d = (p - p[i]) @ nrm
                if d.max() > eps and d.min() < -eps:
                    continue
                if d.max() > eps:
                    nrm = -nrm
                key = tuple(np.round(np.r_[nrm, nrm @ p[i]], 5))
                planes.setdefault(key, (nrm, set()))[1].update((i, j, k))
    faces = []
    for nrm, idx in planes.values():
        idx = sorted(idx)
        c = p[idx].mean(0)
        u = p[idx[0]] - c
        u /= np.linalg.norm(u)
        v = np.cross(nrm, u)
        ang = [math.atan2((p[m] - c) @ v, (p[m] - c) @ u) for m in idx]
        order = [m for _, m in sorted(zip(ang, idx))]
        if nrm @ (c - centre) < 0:
            order = order[::-1]
        faces.append(order)
    return faces


class _Author:
    def __init__(self, prim_path, translation, orientation):
        import isaaclab.sim as sim_utils
        from isaaclab.sim.utils.stage import get_current_stage
        from pxr import Gf, UsdGeom

        self.sim_utils, self.Gf, self.UsdGeom = sim_utils, Gf, UsdGeom
        self.stage = get_current_stage()
        self.path = prim_path
        double = UsdGeom.XformOp.PrecisionDouble
        root = UsdGeom.Xform.Define(self.stage, prim_path)
        root.AddTranslateOp(precision=double).Set(Gf.Vec3d(*(translation or (0.0, 0.0, 0.0))))
        x, y, z, w = orientation if orientation is not None else (0.0, 0.0, 0.0, 1.0)
        root.AddOrientOp(precision=double).Set(Gf.Quatd(w, x, y, z))
        self.root = root.GetPrim()
        self.looks, self.mats = {}, {}

    def look(self, color, rough=0.6, metal=0.0, opacity=1.0) -> str:
        from yam_arena.station import linear_rgb

        key = (tuple(color), rough, metal, opacity)
        if key not in self.looks:
            path = f"{self.path}/Looks/v{len(self.looks)}"
            kw = {"opacity": opacity} if opacity < 1.0 else {}
            vis = self.sim_utils.PreviewSurfaceCfg(diffuse_color=linear_rgb(color), roughness=rough, metallic=metal, **kw)
            vis.func(path, vis)
            self.looks[key] = path
        return self.looks[key]

    def mat(self, key, sf, df, combine="average") -> str:
        if key not in self.mats:
            path = f"{self.path}/Looks/phys_{key}"
            pm = _material(self.sim_utils, sf, df, combine)
            pm.func(path, pm)
            self.mats[key] = path
        return self.mats[key]

    def body(self, path, mass, lin_damp=0.05, ang_damp=0.1, iterations=None, com=None, fixed=False):
        from pxr import PhysxSchema, UsdPhysics

        prim = self.UsdGeom.Xform.Define(self.stage, path).GetPrim()
        rigid = UsdPhysics.RigidBodyAPI.Apply(prim)
        if fixed:
            rigid.CreateKinematicEnabledAttr(True)
        mass_api = UsdPhysics.MassAPI.Apply(prim)
        mass_api.CreateMassAttr(float(mass))
        if com is not None:
            mass_api.CreateCenterOfMassAttr(self.Gf.Vec3f(*(float(v) for v in com)))
        rb = PhysxSchema.PhysxRigidBodyAPI.Apply(prim)
        rb.CreateMaxDepenetrationVelocityAttr(0.3)
        rb.CreateLinearDampingAttr(lin_damp)
        rb.CreateAngularDampingAttr(ang_damp)
        if iterations:
            rb.CreateSolverPositionIterationCountAttr(int(iterations))
            rb.CreateSolverVelocityIterationCountAttr(4)
        return prim

    def _collide(self, prim, mat, offset, patch=0.0):
        from isaaclab.sim.utils import bind_physics_material
        from pxr import PhysxSchema, UsdPhysics

        UsdPhysics.CollisionAPI.Apply(prim)
        cp = PhysxSchema.PhysxCollisionAPI.Apply(prim)
        cp.CreateContactOffsetAttr(offset)
        cp.CreateRestOffsetAttr(0.0)
        if patch:                                    # a rubber pad meets the part over a patch, which resists twisting
            cp.CreateTorsionalPatchRadiusAttr(float(patch))
            cp.CreateMinTorsionalPatchRadiusAttr(float(patch))
        bind_physics_material(str(prim.GetPath()), mat, stage=self.stage)

    def hull(self, path, points, look, mat=None, offset=0.0008, patch=0.0):
        """A convex piece: drawn as its hull's faces, and a convex-hull collider if ``mat`` is given."""
        from isaaclab.sim.utils import bind_visual_material
        from pxr import UsdPhysics, Vt

        pts = np.asarray(points, float)
        faces = hull_faces(pts)
        mesh = self.UsdGeom.Mesh.Define(self.stage, path)
        mesh.CreatePointsAttr(Vt.Vec3fArray([self.Gf.Vec3f(*(float(v) for v in p)) for p in pts]))
        mesh.CreateFaceVertexCountsAttr(Vt.IntArray([len(f) for f in faces]))
        mesh.CreateFaceVertexIndicesAttr(Vt.IntArray([int(i) for f in faces for i in f]))
        mesh.CreateSubdivisionSchemeAttr("none")
        mesh.CreateDoubleSidedAttr(True)
        prim = mesh.GetPrim()
        if look:
            bind_visual_material(str(prim.GetPath()), look, stage=self.stage)
        if mat:
            self._collide(prim, mat, offset, patch)
            UsdPhysics.MeshCollisionAPI.Apply(prim).CreateApproximationAttr("convexHull")
        return prim

    def bar(self, path, centre, rot, size, look, mat=None, offset=0.0008, patch=0.0):
        """A box of ``size`` at ``centre``, its edges along the columns of ``rot``: a box collider (thin plates cannot
        be cooked as convex hulls for the GPU pipeline, and then collide with nothing)."""
        from isaaclab.sim.utils import bind_visual_material

        cube = self.UsdGeom.Cube.Define(self.stage, path)
        cube.CreateSizeAttr(1.0)
        x, y, z, w = _quat(rot)
        cube.AddTranslateOp().Set(self.Gf.Vec3d(*(float(v) for v in centre)))
        cube.AddOrientOp().Set(self.Gf.Quatf(float(w), float(x), float(y), float(z)))
        cube.AddScaleOp().Set(self.Gf.Vec3f(*(float(v) for v in size)))
        prim = cube.GetPrim()
        if look:
            bind_visual_material(str(prim.GetPath()), look, stage=self.stage)
        if mat:
            self._collide(prim, mat, offset, patch)
        return prim

    def wire(self, path, p0, p1, radius, look, mat=None, offset=0.0006, patch=0.0):
        """A round bar from ``p0`` to ``p1`` with rounded ends."""
        from isaaclab.sim.utils import bind_visual_material

        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        d = p1 - p0
        length = float(np.linalg.norm(d))
        x = d / length
        y = np.cross((0.0, 0.0, 1.0) if abs(x[2]) < 0.9 else (1.0, 0.0, 0.0), x)
        y /= np.linalg.norm(y)
        qx, qy, qz, qw = _quat(np.column_stack([x, y, np.cross(x, y)]))
        cap = self.UsdGeom.Capsule.Define(self.stage, path)
        cap.CreateAxisAttr("X")
        cap.CreateHeightAttr(length)
        cap.CreateRadiusAttr(float(radius))
        cap.AddTranslateOp().Set(self.Gf.Vec3d(*(float(v) for v in (p0 + p1) / 2)))
        cap.AddOrientOp().Set(self.Gf.Quatf(float(qw), float(qx), float(qy), float(qz)))
        prim = cap.GetPrim()
        if look:
            bind_visual_material(str(prim.GetPath()), look, stage=self.stage)
        if mat:
            self._collide(prim, mat, offset, patch)
        return prim



# -- spawning ----------------------------------------------------------------------------------------------------------

_SPECS: dict = {}
_PATHS: dict = {}                      # where each kit object's prim was spawned
SMALL = 0.00015                        # contact offset of the fastener's parts and the strips' holes


def _start(cfg, prim_path, translation, orientation, iterations=None, lin_damp=0.05, ang_damp=0.1, com=None, fixed=False):
    spec = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    a.body(prim_path, float(body_of(spec)), iterations=iterations, lin_damp=lin_damp, ang_damp=ang_damp, com=com, fixed=fixed)
    return spec, a


def _looks(a) -> dict:
    return {"steel": a.look(STEEL, rough=0.3, metal=0.9), "brass": a.look(BRASS, rough=0.35, metal=0.9), "alu": a.look(ALU, rough=0.4, metal=0.8),
            "wood": a.look(WOOD, rough=0.8), "vinyl": a.look(VINYL, rough=0.7), "slick": a.look(STEEL, rough=0.3, metal=0.9)}


def _draw(a, prim_path, pieces, mats, patch=0.0, offset=0.0006) -> None:
    looks = _looks(a)
    for n, p in enumerate(pieces):
        path, look, mat = f"{prim_path}/p_{n}", looks[p[-1]], mats.get(p[-1], mats["*"])
        pt = patch if p[-1] == "vinyl" else 0.0
        if p[0] == "hull":
            a.hull(path, p[1], look, mat, offset=offset, patch=pt)
        elif p[0] == "bar":
            a.bar(path, p[1], p[2], p[3], look, mat, offset=offset, patch=pt)
        else:
            a.wire(path, p[1], p[2], p[3], look, mat, offset=offset, patch=pt)


def _mats(a) -> dict:
    return {"*": a.mat("metal", *FRICTION), "vinyl": a.mat("vinyl", *GRIPPY), "slick": a.mat("slick", *SLICK, combine="min"),
            "wood": a.mat("wood", 0.5, 0.4)}


def _filter(a, prim_path, *others) -> None:
    from pxr import UsdPhysics

    rel = UsdPhysics.FilteredPairsAPI.Apply(a.root).CreateFilteredPairsRel()
    for o in others:
        if o:
            rel.AddTarget(prim_path.rsplit("/", 1)[0] + "/" + o)


def _spawn_fixed(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, fixed=True)
    _draw(a, prim_path, pieces_of(spec), _mats(a), offset=SMALL if isinstance(spec, Bench) else 0.0006)
    return a.root


def _spawn_strip(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, iterations=32, ang_damp=0.3)
    _draw(a, prim_path, pieces_of(spec), _mats(a), offset=SMALL)
    return a.root


def _spawn_small(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, iterations=64, ang_damp=0.3)
    mats = _mats(a)
    if isinstance(spec, Prong):
        mats = {**mats, "*": a.mat("prong", *SLICK, combine="min")}
    _draw(a, prim_path, pieces_of(spec), mats, offset=SMALL)
    if isinstance(spec, Stem):
        _filter(a, prim_path, spec.barrel)
    elif isinstance(spec, Prong):
        _filter(a, prim_path, spec.stem, spec.mate)
    return a.root


def _spawn_lever(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, iterations=64, ang_damp=0.3)
    _draw(a, prim_path, pieces_of(spec), _mats(a), patch=PAD_PATCH)
    if spec.which == "pad":
        _filter(a, prim_path, spec.fork)
    return a.root


# -- joints ------------------------------------------------------------------------------------------------------------

def _joints() -> list:
    """Every joint the parts in the scene need: (name, kind, first part, second part)."""
    out = []
    for n, s in _SPECS.items():
        if n not in _PATHS:
            continue
        if isinstance(s, Stem) and s.barrel in _PATHS:
            out.append((f"{n}_slide", "slide", s.barrel, n))
        elif isinstance(s, Prong) and s.stem in _PATHS:
            out.append((f"{n}_hinge", "hinge", s.stem, n))
        elif isinstance(s, Lever) and s.which == "pad" and s.fork in _PATHS:
            out.append((f"{n}_pin", "pin", s.fork, n))
    return out


def _joint_path(j) -> str:
    return f"{_PATHS[j[2]]}/{j[0]}"


def _author(j, environment) -> None:
    """Author one joint from where its two parts are now: disabled first, its frames set, enabled last."""
    from isaaclab.sim.utils.stage import get_current_stage
    from pxr import Gf, PhysxSchema, UsdPhysics

    name, kind, first, second = j
    stage = get_current_stage()
    path = _joint_path(j)
    (p0, q0), (p1, q1) = _pose(environment, first), _pose(environment, second)
    pos0 = (0.0, 0.0, 0.0)
    if kind == "slide":                    # the stem slides down the barrel's axis; the joint's value is minus the press
        jt = UsdPhysics.PrismaticJoint.Define(stage, path)
        jt.CreateJointEnabledAttr().Set(False)
        jt.CreateAxisAttr().Set("Z")
        jt.CreateLowerLimitAttr().Set(float(-TRAVEL))
        jt.CreateUpperLimitAttr().Set(0.0)
        now = -stem_pressed(p0, q0, p1)
    elif kind == "hinge":                  # a prong swings about y through its hinge; + is toward the axis for side +1
        side = int(_SPECS[second].side)
        jt = UsdPhysics.RevoluteJoint.Define(stage, path)
        jt.CreateJointEnabledAttr().Set(False)
        jt.CreateAxisAttr().Set("Y")
        pos0 = (side * HINGE[0], 0.0, HINGE[1])
        lo, hi = sorted((0.0, side * CLOSE))
        jt.CreateLowerLimitAttr().Set(float(lo))
        jt.CreateUpperLimitAttr().Set(float(hi))
        now = side * prong_closed(q0, q1, side)
    else:                                  # the pad lever turns about the pin; + is squeezed
        jt = UsdPhysics.RevoluteJoint.Define(stage, path)
        jt.CreateJointEnabledAttr().Set(False)
        jt.CreateAxisAttr().Set("Y")
        jt.CreateLowerLimitAttr().Set(float(JAW_RANGE[0]))
        jt.CreateUpperLimitAttr().Set(float(JAW_RANGE[1]))
        now = jaw_squeezed(q0, q1)
    jt.CreateBody0Rel().SetTargets([_PATHS[first]])
    jt.CreateBody1Rel().SetTargets([_PATHS[second]])
    jt.CreateLocalPos0Attr().Set(Gf.Vec3f(*(float(v) for v in pos0)))
    jt.CreateLocalRot0Attr().Set(Gf.Quatf(1.0))
    jt.CreateLocalPos1Attr().Set(Gf.Vec3f(0.0, 0.0, 0.0))
    jt.CreateLocalRot1Attr().Set(Gf.Quatf(1.0))
    jt.CreateExcludeFromArticulationAttr().Set(True)
    jt.CreateCollisionEnabledAttr().Set(False)
    prim = jt.GetPrim()
    if kind == "slide":                    # the spring: SPRING[0] with the plunger out, SPRING[1] fully pressed
        drive = UsdPhysics.DriveAPI.Apply(prim, "linear")
        drive.CreateTypeAttr().Set("force")
        drive.CreateStiffnessAttr().Set(float(SPRING_K))
        drive.CreateDampingAttr().Set(float(SPRING_DAMP))
        drive.CreateTargetPositionAttr().Set(float(SPRING[0] / SPRING_K))
        drive.CreateMaxForceAttr().Set(1.0e4)
    elif kind == "hinge":                  # the prongs' own spring, toward each other
        side = int(_SPECS[second].side)
        drive = UsdPhysics.DriveAPI.Apply(prim, "angular")
        drive.CreateTypeAttr().Set("force")
        drive.CreateStiffnessAttr().Set(float(PRONG_K))
        drive.CreateDampingAttr().Set(float(PRONG_K) * 0.02)
        drive.CreateTargetPositionAttr().Set(float(side * 2 * CLOSE))
        drive.CreateMaxForceAttr().Set(1.0e3)
    else:                                  # the pliers' opening spring
        drive = UsdPhysics.DriveAPI.Apply(prim, "angular")
        drive.CreateTypeAttr().Set("force")
        drive.CreateStiffnessAttr().Set(float(OPEN_K))
        drive.CreateDampingAttr().Set(float(OPEN_K) * 0.5)
        drive.CreateTargetPositionAttr().Set(float(OPEN_AT))
        drive.CreateMaxForceAttr().Set(1.0e3)
    PhysxSchema.PhysxJointAPI.Apply(prim)
    jt.CreateJointEnabledAttr().Set(True)       # last write, after the frames
    _MECH[name] = {"start": float(now)}


def _rigid_object(spec, spawn):
    from isaaclab.sim.spawners.spawner_cfg import RigidObjectSpawnerCfg
    from isaaclab.sim.utils import clone
    from isaaclab.utils import configclass
    from isaaclab_arena.assets.object import Object
    from isaaclab_arena.assets.object_type import ObjectType
    from isaaclab_arena.utils.pose import Pose

    @configclass
    class KitSpawnerCfg(RigidObjectSpawnerCfg):
        func: object = clone(spawn)
        kit_name: str = ""

    _SPECS[spec.name] = spec
    _PATHS.pop(spec.name, None)
    quat = tuple(float(v) for v in getattr(spec, "quat", (0.0, 0.0, 0.0, 1.0)))
    return Object(name=spec.name, object_type=ObjectType.RIGID, spawner_cfg=KitSpawnerCfg(kit_name=spec.name),
                  initial_pose=Pose(position_xyz=tuple(float(v) for v in spec.pos), rotation_xyzw=quat))


_SPAWNERS = {Bench: _spawn_fixed, Rack: _spawn_fixed, Stand: _spawn_fixed, Strip: _spawn_strip, Barrel: _spawn_small, Stem: _spawn_small,
             Prong: _spawn_small, Lever: _spawn_lever}
_BOUNDS: dict = {}
_MECH: dict = {}
_WARNED: list = []


# -- run time ----------------------------------------------------------------------------------------------------------

def _t(x):
    return getattr(x, "torch", x)


def _np(x) -> np.ndarray:
    if hasattr(x, "numpy") and not hasattr(x, "detach"):
        return np.asarray(x.numpy(), dtype=np.float64)
    return _t(x).detach().cpu().numpy().astype(np.float64)


def _origin(environment) -> np.ndarray:
    return _np(environment.unwrapped.scene.env_origins[0])


def write_pose(environment, name: str, pos, quat_xyzw=(0.0, 0.0, 0.0, 1.0)) -> None:
    """Put a loose object at ``pos`` (relative to the env origin), ``quat_xyzw``, at rest."""
    import torch

    asset = environment.unwrapped.scene[name]
    dev = _t(asset.data.root_link_pose_w).device
    pose = torch.tensor([[*(np.asarray(pos, float) + _origin(environment)), *quat_xyzw]], dtype=torch.float32, device=dev)
    vel = torch.zeros((1, 6), dtype=torch.float32, device=dev)
    for stem, kw in (("write_root_pose_to_sim", {"root_pose": pose}), ("write_root_velocity_to_sim", {"root_velocity": vel})):
        fn = getattr(asset, f"{stem}_index", None)
        if fn is not None:
            fn(env_ids=[0], **kw)
        else:
            getattr(asset, stem)(*kw.values())




def _pose(environment, name: str) -> tuple:
    pose = _np(environment.unwrapped.scene[name].data.root_link_pose_w)[0]
    return pose[:3] - _origin(environment), pose[3:7]



def _disarm() -> None:
    """Switch every joint off (before a reset puts the parts back)."""
    from isaaclab.sim.utils.stage import get_current_stage

    stage = get_current_stage()
    for j in _joints():
        prim = stage.GetPrimAtPath(_joint_path(j))
        if prim and prim.IsValid():
            prim.GetAttribute("physics:jointEnabled").Set(False)


def _warn(text: str) -> None:
    if text not in _WARNED:
        _WARNED.append(text)
        print(f"[clecokit] {text}", file=sys.stderr, flush=True)


def _arm(environment) -> None:
    """Join the parts as the reset left them."""
    _MECH.clear()
    for j in _joints():
        try:
            _author(j, environment)
        except Exception as err:                     # noqa: BLE001
            _warn(f"{j[0]}: {err!r}")
    _PUSH.clear()
    _carry(environment)


_PUSH: dict = {}


def push(environment, name: str, force=(0.0, 0.0, 0.0)) -> None:
    """Test rigs only: a steady force on a part (world axes), until changed."""
    _PUSH[name] = np.asarray(force, float)
    _carry(environment)


def _carry(environment) -> None:
    """Hold on every fastener part the upward force that carries its body's extra weight (and a test rig's push)."""
    import torch

    for n, spec in _SPECS.items():
        extra = (body_of(spec) - float(spec.mass)) * 9.81
        if n not in _PATHS or (extra <= 0.0 and n not in _PUSH):
            continue
        try:
            asset = environment.unwrapped.scene[n]
            f = np.array([0.0, 0.0, extra]) + _PUSH.get(n, 0.0)
            ft = torch.tensor([[[float(v) for v in f]]], dtype=torch.float32, device=asset.device)
            asset.permanent_wrench_composer.set_forces_and_torques_index(forces=ft, torques=torch.zeros_like(ft), is_global=True)
        except Exception as err:                     # noqa: BLE001
            _warn(f"carry {n}: {err!r}")


def _local_bounds(spec) -> tuple:
    if spec.name not in _BOUNDS:
        pts = piece_points(pieces_of(spec))
        _BOUNDS[spec.name] = (pts.min(0), pts.max(0))
    return _BOUNDS[spec.name]


def _kit_state(environment, spec) -> KitState:
    asset = environment.unwrapped.scene[spec.name]
    pose = _np(asset.data.root_link_pose_w)[0]
    pos, quat = pose[:3] - _origin(environment), pose[3:7]
    vel = _np(asset.data.root_vel_w)[0] if hasattr(asset.data, "root_vel_w") else np.zeros(6)
    lo, hi = _local_bounds(spec)
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    pts = corners @ _rotation(quat).T + pos
    return KitState(pos=pos, quat_xyzw=quat, lin_vel=vel[:3], ang_vel=vel[3:6], low=pts.min(0), high=pts.max(0))


def finger_points(environment) -> list:
    """The grasp point of each gripper, left then right (world, relative to the env origin)."""
    from yam_arena.constants import TCP_OFFSET

    base = environment.unwrapped
    origin = _origin(environment)
    pts = []
    for arm in ("left_robot", "right_robot"):
        robot = base.scene[arm]
        pose = _np(robot.data.body_link_pose_w)[0][list(robot.body_names).index("gripper")]
        pts.append(pose[:3] + _rotation(pose[3:7]) @ np.array(TCP_OFFSET, float) - origin)
    return pts


def finger_frames(environment) -> list:
    """Each gripper's own rotation as the robot has it, left then right: columns are its closing axis, the axis
    across its fingers, and the axis its fingers point along."""
    base = environment.unwrapped
    out = []
    for arm in ("left_robot", "right_robot"):
        robot = base.scene[arm]
        pose = _np(robot.data.body_link_pose_w)[0][list(robot.body_names).index("gripper")]
        out.append(_rotation(pose[3:7]))
    return out


def gripper_points(environment) -> list:
    """Points on each gripper that could touch something held between or beside its fingers, left gripper then right
    (world, relative to the env origin): along both fingers' inner and outer faces, from their tips back to the palm,
    and the palm's middle. The fingers' opening is read from their joints."""
    from yam_arena.constants import PAD_TIP_PAST_TCP, TCP_OFFSET

    base = environment.unwrapped
    origin = _origin(environment)
    out = []
    for arm in ("left_robot", "right_robot"):
        robot = base.scene[arm]
        pose = _np(robot.data.body_link_pose_w)[0][list(robot.body_names).index("gripper")]
        rot = _rotation(pose[3:7])
        tcp = pose[:3] + rot @ np.array(TCP_OFFSET, float) - origin
        q, names = _np(robot.data.joint_pos)[0], list(robot.joint_names)
        pts = [tcp - PALM_BACK * rot[:, 2]]
        for side, joint in ((-1.0, "joint7"), (1.0, "joint8")):
            half = abs(float(q[names.index(joint)]))
            for depth in (PAD_TIP_PAST_TCP, 0.0, -PALM_BACK / 2, -PALM_BACK):
                for face in (0.0, FINGER_THICK):
                    pts.append(tcp + side * (half + face) * rot[:, 0] + depth * rot[:, 2])
        out.append(pts)
    return out


def arm_points(environment) -> list:
    """``gripper_points`` with the middle of each wrist link added (the two links above the gripper), for judging
    whether an arm is clear of a part."""
    base = environment.unwrapped
    origin = _origin(environment)
    out = gripper_points(environment)
    for pts, arm in zip(out, ("left_robot", "right_robot")):
        robot = base.scene[arm]
        poses, names = _np(robot.data.body_link_pose_w)[0], list(robot.body_names)
        for link in ("link4", "link5", "gripper"):
            if link in names:
                pts.append(poses[names.index(link)][:3] - origin)
    return out


# -- hooking yam_arena -------------------------------------------------------------------------------------------------

_STEP: list = []
_RESET: list = []
_ENV: dict = {"env": None}


def on_step(fn):
    _STEP.append(fn)
    return fn


def on_reset(fn):
    _RESET.append(fn)
    return fn


def env():
    return _ENV["env"]



def _patch_scene(scene) -> None:
    if getattr(scene, "_clecokit_patched", False):
        return
    stock_object, stock_states = scene.task_object, scene.object_states

    def task_object(spec):
        for kind, spawn in _SPAWNERS.items():
            if isinstance(spec, kind):
                return _rigid_object(spec, spawn)
        return stock_object(spec)

    def object_states(environment, names):
        mine = {n for n in names if isinstance(_SPECS.get(n), tuple(_SPAWNERS))}
        plain = [n for n in names if n not in mine]
        out = stock_states(environment, plain) if plain else {}
        for n in mine:
            out[n] = _kit_state(environment, _SPECS[n])
        return {n: out[n] for n in names}

    scene.task_object = task_object
    scene.object_states = object_states
    scene._clecokit_patched = True


def _patch_embodiment(module) -> None:
    cls = module.YamArenaEmbodiment
    if getattr(cls, "_clecokit_patched", False):
        return
    stock_step, stock_reset = cls._task_step, cls.reset

    def _task_step(self, *a, **k):
        _ENV["env"] = self._env
        _carry(self._env)
        for fn in _STEP:
            fn(self._env)
        return stock_step(self, *a, **k)

    def reset(self, *a, **k):
        # The joints have to be whole before the reset's settling steps and first picture: switch them off, let the
        # environment put the parts back, then author them afresh from where the parts are.
        base, saved, had = None, None, False
        try:
            self._ensure_sim(None)
            base = self._env.unwrapped
            env_reset = base.reset
            saved, had = vars(base).get("reset"), "reset" in vars(base)

            def reset_then_arm(*aa, **kk):
                _disarm()
                result = env_reset(*aa, **kk)
                _arm(self._env)
                return result

            base.reset = reset_then_arm
        except Exception as err:                     # noqa: BLE001
            print(f"[clecokit] the joints were not re-made around the reset: {err!r}", file=sys.stderr, flush=True)
            base = None
        try:
            obs = stock_reset(self, *a, **k)
        finally:
            if base is not None:
                if had:
                    base.reset = saved
                else:
                    del base.reset
        _ENV["env"] = self._env
        for fn in _RESET:
            fn(self._env)
        return obs

    cls._task_step, cls.reset = _task_step, reset
    cls._clecokit_patched = True


class _Finder(importlib.abc.MetaPathFinder):
    targets = {"yam_arena.scene": _patch_scene, "yam_arena.inspect_embodiment": _patch_embodiment}

    def find_spec(self, fullname, path, target=None):
        if fullname not in self.targets:
            return None
        sys.meta_path.remove(self)
        try:
            spec = importlib.util.find_spec(fullname)
        finally:
            sys.meta_path.insert(0, self)
        if spec is None or spec.loader is None:
            return None
        loader, patch = spec.loader, self.targets[fullname]
        stock_exec = loader.exec_module

        def exec_module(module):
            stock_exec(module)
            patch(module)

        loader.exec_module = exec_module
        return spec


def install() -> None:
    """Hook yam_arena (now for modules already imported, otherwise when they are). Idempotent."""
    for name, patch in _Finder.targets.items():
        if name in sys.modules:
            patch(sys.modules[name])
    if not any(isinstance(f, _Finder) for f in sys.meta_path):
        sys.meta_path.insert(0, _Finder())


install()
