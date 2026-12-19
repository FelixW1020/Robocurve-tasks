"""clampkit: a sanitary clamp ("tri-clamp") joint for yam_arena task files: a fixed outlet ferrule, a 90 degree clamp
elbow, a beaded clamp gasket, and a single-pin clamp made of two hinged halves, a swing bolt and a wing nut.

    import pathlib, sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from clampkit import Bolt, Elbow, Gasket, Half, Nut, Outlet, on_reset, on_step

Frames (m):

- :class:`Outlet`: the machine side, fixed: a ferrule facing down on a short drop pipe, hung from a bar on a post.
  ``pos`` is the middle of the ferrule's sealing face; its z is up (into the pipe); the bar runs along its x.
- :class:`Elbow`: a 90 degree clamp elbow, one loose rigid part. ``pos`` is the middle of the sealing face of the end
  that goes on the joint; its z points out of that face; its other end points along its x.
- :class:`Gasket`: the clamp gasket, one loose rigid part. ``pos`` is its middle; its z is its axis.
- :class:`Half`: one half of the clamp. With the clamp shut, both halves have the same frame: the middle of the ring,
  z along its axis, x toward the hinge pin. The ``held`` half is the one on the -y side (it has the slotted lug); the
  ``swing`` half is on the +y side (the bolt hangs on its lug) and turns about the hinge pin as the clamp opens.
- :class:`Bolt`: the swing bolt. ``pos`` is the middle of its pivot pin; its x runs along the bolt to its free end;
  its z is the pin.
- :class:`Nut`: the wing nut. ``pos`` is the middle of its bearing face, on the bolt's axis; its x is the bolt's; its
  wings stand along its z.

Every shape is built from numbers in NumPy when the task file is read, so the same numbers serve the scene, the
scoring and the offline checks. Isaac Sim is reached only when the scene is built.

The structure follows the kits used by tasks already in this repository (Box subclasses so the loader accepts the
parts, custom spawners, hooks installed through ``sys.meta_path``, passive joints authored afresh at every reset, a
threaded part drawn along by a driven joint as it is turned).
"""

from __future__ import annotations

import importlib.abc
import importlib.util
import math
import sys
from dataclasses import dataclass, field

import numpy as np
from yam_arena.task_file import Box, ObjectState

__all__ = ["Bolt", "Elbow", "Gasket", "Half", "KitState", "Nut", "Outlet", "arm_points", "bolt_out", "bolt_pose", "env",
           "finger_frames", "finger_points", "gripper_points", "install", "joint_fit", "mechanism", "nut_pose", "on_reset",
           "on_step", "place", "ring_fit", "seat_distance", "swing_open", "swing_pose", "to_local", "turn_z", "write_pose"]

IN = 0.0254

# -- the ferrule (the 1 in and 1 1/2 in sizes share one flange) ---------------------------------------------------------------
FLANGE_R = 0.02525             # 50.5 mm across the flange (a maker's sheet; others give 1.984 in)
TUBE_R = 0.01905               # 1 1/2 in tube (38.1 mm)
BORE_R = 0.0174                # 34.8 mm bore (the same sheet)
RIM_T = 0.00285                # thickness of the flange at its edge (an estimate)
TAPER = math.radians(20.0)     # slope of the flange's back (an estimate)
NECK_Z = RIM_T + (FLANGE_R - TUBE_R) * math.tan(TAPER)      # where the back meets the tube: 5.1 mm behind the face
BEAD_R = 1.718 * IN / 2        # the gasket's bead lies on a 43.6 mm circle (a dealer's table, read as the bead's diameter)

# -- the gasket ---------------------------------------------------------------------------------------------------------------
GASKET_OUT = 0.02525           # 50.5 mm outside (the maker's sheet)
GASKET_IN = 0.0175             # 35 mm hole (the same sheet)
WEB = 0.002                    # thickness of the flat part (an estimate)
OVER_BEAD = 0.0048             # thickness over the bead on both faces (the same sheet)
BEAD_UP = (OVER_BEAD - WEB) / 2        # the bead stands 1.4 mm proud of each face
BEAD_RHO = 0.0016              # radius of the bead's round section (an estimate): 3.2 mm wide at the face
BEAD_HALF = math.sqrt(BEAD_RHO ** 2 - (BEAD_RHO - BEAD_UP) ** 2)
GASKET_MASS = 0.005            # kg (an estimate)
GROOVE_D = BEAD_UP + 0.0001    # depth of the groove in a ferrule's face
LAND_IN = BEAD_R - BEAD_HALF - 0.0003  # the face inside the groove ends here ...
LAND_OUT = BEAD_R + BEAD_HALF + 0.0003 # ... and the face outside it starts here
SEG = 16                       # the gasket and the lands are built in this many pieces round the axis
PAD_PATCH = 0.003              # radius of the patch over which a rubber gripper pad meets a part (an estimate)

# -- the elbow ----------------------------------------------------------------------------------------------------------------
ELBOW_A = 2.750 * IN           # centre to face (a maker's table for the 1 1/2 in 90 degree clamp elbow)
ELBOW_R = 2.250 * IN           # radius of the bend's centre line (the same table)
ELBOW_MASS = 0.440 * 0.45359237        # kg: 0.440 lb (a dealer's listing for the 1 1/2 in elbow)
ELBOW_COM = (0.0248, 0.0, -0.0451)     # from the two flanges (31 g each) and the tube between them
BEND = 6                       # the bend is built from this many round pieces

# -- the outlet ---------------------------------------------------------------------------------------------------------------
STUB = 0.075                   # the drop pipe above the ferrule's face
BAR = (0.040, 0.030)           # the bar it hangs from: width, depth

# -- the clamp (single pin, 1 to 1 1/2 in size) -------------------------------------------------------------------------------
CL_LIP = 0.0222                # 44.4 mm across the inside of the ring (the maker's sheet)
CL_ROOT = 0.0268               # 53.6 mm across the bottom of its groove (the same sheet; others give 2.122 in)
CL_OUT = 0.034                 # outside radius of the ring (an estimate)
CL_HALF = 0.0095               # half the ring's width along the axis (an estimate)
FLANK0 = WEB / 2 + RIM_T       # the two flanges' backs start this far from the gasket's middle plane
GROOVE_PLAY = 0.0004           # the groove is this much wider, each side, than the two flanges with the halves' frames together
#                                (an estimate): a tight clamp's halves stand 1.1 mm further in, where the flanks meet the backs
HINGE_R = 0.0375               # the hinge pin, out from the ring's middle (an estimate)
LUG_GAP = 0.004                # between the two lugs' faces when the clamp is tight on a joint (an estimate)
LUG_T = 0.010                  # a lug's thickness (an estimate)
LUG_HALF = 0.0095              # half a lug's height along the axis: as wide as the ring (an estimate)
LUG_IN, LUG_OUT, TINE_OUT = 0.030, 0.060, 0.056     # the lugs reach out this far; the slotted lug's tines end sooner
SLOT_IN, SLOT_HALF = 0.042, 0.0054     # the slot between the tines: its closed end, half its width
PIVOT = (-0.050, LUG_GAP / 2 + LUG_T / 2)          # the bolt's pivot pin, in the swing half's frame (an estimate)
SEAT_Y = -(LUG_GAP / 2 + LUG_T)        # the face of the slotted lug the nut bears on, in the held half's frame
SEAT_S = PIVOT[1] - SEAT_Y     # ... which is this far along the shut bolt from its pivot: 19 mm
ARC = (4.0, 176.0)             # each half's ring runs between these angles from the hinge (degrees)
CL_SEG = 8                     # ... in this many pieces
HALF_MASS = 0.090              # kg each half; with the bolt and nut the clamp weighs 0.24 kg (dealers list 0.41 to
BOLT_MASS, NUT_MASS = 0.030, 0.030     # 0.64 lb for this size; the split between the parts is an estimate)
BOLT_R = 0.00476               # a 3/8 in bolt (an estimate)
BOLT_L = 0.064                 # pivot to free end (an estimate)
PITCH = IN / 16                # 3/8-16 thread: 1.59 mm a turn (an estimate)
NUT_R, NUT_NECK, NUT_L = 0.008, 0.0065, 0.040      # a long-bodied ("rocket") wing nut: its collar's and body's radius, its length (estimates)
NUT_COLLAR = 0.006             # the collar's length
WING = (0.016, 0.005, 0.017, 0.005)    # each wing: length along the bolt, thickness, height, and where it starts from the axis
WING_X = 0.022                 # the wings start this far from the bearing face
WING_AT = WING_X + WING[0] / 2 # ... and their middle is here
WING_TIP = WING[3] + WING[2]   # ... and their tips this far from the axis
BACK_OFF = 1.25                # the nut starts this many turns short of bearing on a tight clamp's lug
S_START = SEAT_S + BACK_OFF * PITCH
S_RANGE = (SEAT_S - 0.004, BOLT_L - NUT_L)          # the nut cannot come off the bolt
SWING_RANGE = (-2.5, 130.0)    # the swing half's opening (degrees; the lugs meet at -2.7)
BOLT_RANGE = (-3.0, 130.0)     # the bolt's swing out of the slot (degrees from lying shut)
HINGE_DRAG = 0.03              # N m of friction in the hinge pin (an estimate) ...
PIVOT_DRAG = 0.012             # ... and in the bolt's pivot
SLIP = 2.0                     # degrees: a pin holds like a spring up to this far from where it last slipped to, then slips
THREAD_K = 20000.0             # N/m: how hard the thread draws the nut along for every metre it has been turned on
THREAD_DAMP = 30.0             # N s/m
THREAD_PULL = 30.0             # N: the most a hand-tightened wing nut draws (an estimate)
THREAD_DRAG = 0.003            # N m s/rad of friction in the thread (an estimate)
PRELOAD_MAX = 1.0              # the nut can be turned at most this many turns past bearing

STEEL = (0.74, 0.75, 0.77)
RUBBER = (0.93, 0.93, 0.90)
FRICTION = (0.6, 0.5)          # steel parts (estimates)
GRIPPY = (0.9, 0.8)            # the rubber gasket (an estimate)
PALM_BACK = 0.065
FINGER_THICK = 0.012
FRAME = (0.36, 0.40, 0.45)


# -- geometry (pure) -------------------------------------------------------------------------------------------------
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



def _yaw_about(quat_a, quat_b) -> float:
    """How far part b is turned from part a about a's z, anticlockwise seen from a's +z (degrees, -180..180)."""
    rel = _rotation(quat_a).T @ _rotation(quat_b)
    return math.degrees(math.atan2(rel[1, 0], rel[0, 0]))


# -- shapes (pure) ---------------------------------------------------------------------------------------------------------
# A part's shape is a list of pieces in its own frame: ("hull", points, look), ("bar", centre, rot, size, look) or
# ("wire", p0, p1, radius, look).

def _circle(radius: float, sides: int = 24) -> np.ndarray:
    a = 2 * math.pi * np.arange(sides) / sides
    return np.column_stack([radius * np.cos(a), radius * np.sin(a)])


def _rings(rings, axis: str = "z", sides: int = 24) -> np.ndarray:
    """Points on circles (radius, place along the axis) round the part's z or x axis."""
    out = []
    for r, h in rings:
        c = _circle(r, sides)
        out.append(np.column_stack([c, np.full(sides, h)]) if axis == "z" else np.column_stack([np.full(sides, h), c]))
    return np.vstack(out)


def flank(radius: float) -> float:
    """How far from the gasket's middle plane a flange's sloping back lies at this radius, on a made-up joint."""
    return FLANK0 + (FLANGE_R - radius) * math.tan(TAPER)


def ferrule_pieces(sign: float = 1.0) -> list:
    """A ferrule's flange, its sealing face at z = 0 and its tube on the +z side (``sign`` 1) or the -z side (-1): the
    rim and sloping back, the face inside the gasket's groove, and the face outside it."""
    out = [("hull", _rings([(FLANGE_R, sign * GROOVE_D), (FLANGE_R, sign * RIM_T), (TUBE_R, sign * NECK_Z)]), "steel"),
           ("hull", _rings([(LAND_IN, 0.0), (LAND_IN, sign * GROOVE_D)], sides=32), "steel")]
    wide = FLANGE_R - LAND_OUT
    for k in range(SEG):
        rot = _rz(2 * math.pi * (k + 0.5) / SEG)
        out.append(("bar", rot @ np.array([LAND_OUT + wide / 2, 0.0, sign * GROOVE_D / 2]), rot,
                    (wide, 2 * FLANGE_R * math.tan(math.pi / SEG), GROOVE_D), "steel"))
    return out


def outlet_pieces(drop: float, post: float) -> list:
    """The fixed outlet: its ferrule, the drop pipe, the bar and the post. ``drop``: the face's height above the
    table; ``post``: how far along x the post stands."""
    top = STUB + BAR[1]
    return ferrule_pieces(1.0) + [
        ("hull", _rings([(TUBE_R, NECK_Z), (TUBE_R, STUB)]), "steel"),
        ("bar", np.array([post / 2, 0.0, STUB + BAR[1] / 2]), np.eye(3), (post + BAR[0], BAR[0], BAR[1]), "frame"),
        ("bar", np.array([post, 0.0, (top - BAR[1] - drop) / 2]), np.eye(3), (BAR[0], BAR[0], top - BAR[1] + drop), "frame"),
        ("bar", np.array([post, 0.0, -drop + 0.004]), np.eye(3), (0.14, 0.14, 0.008), "frame")]


def bend_point(t: float) -> np.ndarray:
    """A point on the centre line of the elbow's bend, ``t`` radians round from the end that goes on the joint."""
    return np.array([ELBOW_R * (1 - math.cos(t)), 0.0, -(ELBOW_A - ELBOW_R) - ELBOW_R * math.sin(t)])


def elbow_pieces() -> list:
    out = ferrule_pieces(-1.0) + [("hull", _rings([(TUBE_R, -NECK_Z), (TUBE_R, -(ELBOW_A - ELBOW_R))]), "steel")]
    ring = _circle(TUBE_R, 16)
    def cut(t):                                  # the tube's round section at t
        radial = np.array([-math.cos(t), 0.0, -math.sin(t)])          # from the bend's centre outward
        return bend_point(t) + ring[:, :1] * radial + ring[:, 1:] * np.array([0.0, 1.0, 0.0])
    for k in range(BEND):
        out.append(("hull", np.vstack([cut(math.pi / 2 * k / BEND), cut(math.pi / 2 * (k + 1) / BEND)]), "steel"))
    z = -ELBOW_A
    for rings in ([(TUBE_R, ELBOW_R), (TUBE_R, ELBOW_A - NECK_Z)], [(TUBE_R, ELBOW_A - NECK_Z), (FLANGE_R, ELBOW_A - RIM_T), (FLANGE_R, ELBOW_A)]):
        out.append(("hull", _rings(rings, axis="x") + np.array([0.0, 0.0, z]), "steel"))
    return out


def gasket_pieces() -> list:
    out = []
    wide = GASKET_OUT - GASKET_IN
    corner = BEAD_R + BEAD_R * (1 - math.cos(math.pi / SEG)) / 2
    for k in range(SEG):
        rot = _rz(2 * math.pi * (k + 0.5) / SEG)
        out.append(("bar", rot @ np.array([GASKET_IN + wide / 2, 0.0, 0.0]), rot, (wide, 2 * GASKET_OUT * math.tan(math.pi / SEG), WEB), "rubber"))
        a0, a1 = 2 * math.pi * k / SEG, 2 * math.pi * (k + 1) / SEG
        for s in (1.0, -1.0):
            z = s * (WEB / 2 + BEAD_UP - BEAD_RHO)
            out.append(("wire", (corner * math.cos(a0), corner * math.sin(a0), z), (corner * math.cos(a1), corner * math.sin(a1), z), BEAD_RHO, "rubber"))
    return out


def half_pieces(which: str) -> list:
    """One half of the clamp's ring (``held``: the -y side, with the slotted lug; ``swing``: the +y side, with the bolt's
    lug): the band, the groove's two sloping flanks, the hinge knuckle and the lug."""
    sgn = -1.0 if which == "held" else 1.0
    out = []
    step = math.radians(ARC[1] - ARC[0]) / CL_SEG
    thick = CL_OUT - CL_ROOT
    for k in range(CL_SEG):
        a = sgn * (math.radians(ARC[0]) + (k + 0.5) * step)
        rot = _rz(a)
        out.append(("bar", rot @ np.array([CL_ROOT + thick / 2, 0.0, 0.0]), rot, (thick, 2 * CL_OUT * math.tan(step / 2), 2 * CL_HALF), "steel"))
        for s in (1.0, -1.0):
            pts = [_rz(a + e * step / 2) @ np.array([r, 0.0, s * z]) for e in (-1.0, 1.0) for r in (CL_LIP, CL_ROOT) for z in (flank(r) + GROOVE_PLAY, CL_HALF)]
            out.append(("hull", np.array(pts), "steel"))
    box = lambda x0, x1, y0, y1, z0, z1: ("bar", np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]), np.eye(3),   # noqa: E731
                                          (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), "steel")
    g = LUG_GAP / 2
    if which == "held":
        out.append(box(LUG_IN, HINGE_R + 0.004, -0.008, -0.0005, -LUG_HALF, -0.0003))
        out.append(box(-SLOT_IN, -LUG_IN, SEAT_Y, -g, -LUG_HALF, LUG_HALF))
        out.append(box(-TINE_OUT, -SLOT_IN, SEAT_Y, -g, SLOT_HALF, LUG_HALF))
        out.append(box(-TINE_OUT, -SLOT_IN, SEAT_Y, -g, -LUG_HALF, -SLOT_HALF))
    else:
        out.append(box(LUG_IN, HINGE_R + 0.004, 0.0005, 0.008, 0.0003, LUG_HALF))
        out.append(box(-LUG_OUT, -LUG_IN, g, g + LUG_T, -LUG_HALF, LUG_HALF))
    return out


def bolt_pieces() -> list:
    return [("wire", (0.004, 0.0, 0.0), (BOLT_L - BOLT_R, 0.0, 0.0), BOLT_R, "steel")]


def nut_pieces() -> list:
    out = [("hull", _rings([(NUT_R, 0.0), (NUT_R, NUT_COLLAR)], axis="x", sides=16), "steel"),
           ("hull", _rings([(NUT_NECK, NUT_COLLAR), (NUT_NECK, NUT_L)], axis="x", sides=16), "steel")]
    for s in (1.0, -1.0):
        out.append(("bar", np.array([WING_X + WING[0] / 2, 0.0, s * (WING[3] + WING[2] / 2)]), np.eye(3), (WING[0], WING[1], WING[2]), "steel"))
    return out


def piece_points(pieces) -> np.ndarray:
    """Corner points of a list of pieces (for bounds and for measuring how near a gripper is)."""
    out = []
    for p in pieces:
        if p[0] == "hull":
            out.append(np.asarray(p[1], float))
        elif p[0] == "bar":
            c, rot, size = np.asarray(p[1], float), np.asarray(p[2], float), np.asarray(p[3], float)
            out.append(np.array([c + rot @ (np.array([sx, sy, sz]) * size / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]))
        else:
            p0, p1, r = np.asarray(p[1], float), np.asarray(p[2], float), float(p[3])
            out.append(np.array([q + d for q in (p0, p1, (p0 + p1) / 2) for d in r * np.vstack([np.eye(3), -np.eye(3)])]))
    return np.vstack(out)


# -- where the parts are (pure) -----------------------------------------------------------------------------------------------
def swing_pose(held_pos, held_quat, open_deg: float) -> tuple:
    """The swing half's pose when the clamp stands open ``open_deg`` degrees about its hinge pin."""
    rot = _rotation(held_quat)
    pin = np.array([HINGE_R, 0.0, 0.0])
    turn = _rz(-math.radians(open_deg))
    return np.asarray(held_pos, float) + rot @ (pin - turn @ pin), _quat(rot @ turn)


def swing_open(held_quat, swing_quat) -> float:
    """How far the clamp stands open (degrees; 0 with the two halves' frames together)."""
    return -_yaw_about(held_quat, swing_quat)


def bolt_pose(swing_pos, swing_quat, out_deg: float) -> tuple:
    """The bolt's pose when it is swung ``out_deg`` degrees out from lying shut across the lugs (90: straight out)."""
    rot = _rotation(swing_quat)
    return (np.asarray(swing_pos, float) + rot @ np.array([PIVOT[0], PIVOT[1], 0.0]), _quat(rot @ _rz(-(math.pi / 2 + math.radians(out_deg)))))


def bolt_out(swing_quat, bolt_quat) -> float:
    """How far the bolt is swung out from lying shut (degrees)."""
    return (-90.0 - _yaw_about(swing_quat, bolt_quat) + 180.0) % 360.0 - 180.0


def nut_pose(bolt_pos, bolt_quat, along: float, turn_deg: float = 0.0) -> tuple:
    """The nut's pose with its bearing face ``along`` metres from the bolt's pivot, turned ``turn_deg`` on the bolt."""
    rot = _rotation(bolt_quat)
    return np.asarray(bolt_pos, float) + rot[:, 0] * along, _quat(rot @ _rx(math.radians(turn_deg)))


def nut_along(bolt_pos, bolt_quat, nut_pos) -> float:
    return float((np.asarray(nut_pos, float) - np.asarray(bolt_pos, float)) @ _rotation(bolt_quat)[:, 0])


def nut_turn(bolt_quat, nut_quat) -> float:
    """The nut's turn on the bolt (degrees about the bolt's x, -180..180). Tightening makes it fall."""
    rel = _rotation(bolt_quat).T @ _rotation(nut_quat)
    return math.degrees(math.atan2(rel[2, 1], rel[1, 1]))


def seat_distance(held_pos, held_quat, bolt_pos) -> float:
    """From the bolt's pivot to the face of the slotted lug the nut bears on, measured square to that face (m)."""
    return float(to_local(bolt_pos, held_pos, held_quat)[1] - SEAT_Y)


def tilt_between(quat_a, quat_b) -> float:
    """Angle between two parts' z axes (degrees)."""
    return math.degrees(math.acos(max(-1.0, min(1.0, float(_rotation(quat_a)[:, 2] @ _rotation(quat_b)[:, 2])))))


def joint_fit(outlet_pos, outlet_quat, gasket_pos, gasket_quat, elbow_pos, elbow_quat) -> dict:
    """How the joint is made up. ``gasket_off``, ``elbow_off``: the gasket's middle and the elbow's face from the
    outlet's axis (m); ``gasket_gap``: how far the gasket's flat face is from the outlet's face (m, 0 when on it);
    ``elbow_gap``: how far the two ferrules' faces are apart beyond the gasket's thickness (m, 0 with both on the
    gasket); ``gasket_tilt``, ``elbow_tilt``: degrees from the outlet's axis."""
    g = to_local(gasket_pos, outlet_pos, outlet_quat)
    e = to_local(elbow_pos, outlet_pos, outlet_quat)
    return {"gasket_off": float(np.hypot(g[0], g[1])), "gasket_gap": float(-g[2] - WEB / 2), "gasket_tilt": tilt_between(outlet_quat, gasket_quat),
            "elbow_off": float(np.hypot(e[0], e[1])), "elbow_gap": float(-e[2] - WEB), "elbow_tilt": tilt_between(outlet_quat, elbow_quat)}


def ring_fit(half_pos, half_quat, outlet_pos, outlet_quat) -> dict:
    """Where one half of the clamp sits on the joint: ``off``: its ring's middle from the outlet's axis (m); ``up``:
    its middle plane above the gasket's on a made-up joint (m); ``tilt``: degrees from the outlet's axis."""
    h = to_local(half_pos, outlet_pos, outlet_quat)
    return {"off": float(np.hypot(h[0], h[1])), "up": float(h[2] + WEB / 2), "tilt": tilt_between(outlet_quat, half_quat)}


# -- the parts -----------------------------------------------------------------------------------------------------------

class _Part(Box):
    def _check(self) -> None:
        if not self.name.isidentifier():
            raise ValueError(f"object name {self.name!r} must be a Python identifier")


@dataclass(frozen=True)
class Outlet(_Part):
    """The fixed outlet. ``drop``: its face's height above the table; ``post``: how far along its x the post stands."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = 5.0
    drop: float = 0.21
    post: float = 0.30


@dataclass(frozen=True)
class Elbow(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = ELBOW_MASS


@dataclass(frozen=True)
class Gasket(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = GASKET_MASS


@dataclass(frozen=True)
class Half(_Part):
    """One half of the clamp: ``which`` is ``held`` or ``swing``; a swing half names the ``held`` half it hinges on."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = HALF_MASS
    which: str = "held"
    held: str = ""


@dataclass(frozen=True)
class Bolt(_Part):
    """The swing bolt, pivoted on the ``swing`` half's lug."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = BOLT_MASS
    swing: str = ""


@dataclass(frozen=True)
class Nut(_Part):
    """The wing nut on ``bolt``."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = NUT_MASS
    bolt: str = ""


def pieces_of(spec) -> list:
    if isinstance(spec, Outlet):
        return outlet_pieces(float(spec.drop), float(spec.post))
    if isinstance(spec, Elbow):
        return elbow_pieces()
    if isinstance(spec, Gasket):
        return gasket_pieces()
    if isinstance(spec, Half):
        return half_pieces(spec.which)
    if isinstance(spec, Bolt):
        return bolt_pieces()
    return nut_pieces()



@dataclass(frozen=True)
class KitState(ObjectState):
    """A kit object as the simulator has it; ``pos`` is its own origin (see each class)."""

    joints: dict = field(default_factory=dict)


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


def _start(cfg, prim_path, translation, orientation, iterations=None, lin_damp=0.05, ang_damp=0.1, com=None, fixed=False):
    spec = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    a.body(prim_path, float(spec.mass), iterations=iterations, lin_damp=lin_damp, ang_damp=ang_damp, com=com, fixed=fixed)
    return spec, a


def _draw(a, prim_path, pieces, looks, mat, patch=0.0, offset=0.0006) -> None:
    for n, p in enumerate(pieces):
        path, look = f"{prim_path}/p_{n}", looks[p[-1]]
        if p[0] == "hull":
            a.hull(path, p[1], look, mat, offset=offset, patch=patch)
        elif p[0] == "bar":
            a.bar(path, p[1], p[2], p[3], look, mat, offset=offset, patch=patch)
        else:
            a.wire(path, p[1], p[2], p[3], look, mat, offset=offset, patch=patch)


def _steel(a) -> dict:
    return {"steel": a.look(STEEL, rough=0.3, metal=0.9), "frame": a.look(FRAME, rough=0.6), "rubber": a.look(RUBBER, rough=0.8)}


def _spawn_outlet(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, fixed=True)
    _draw(a, prim_path, pieces_of(spec), _steel(a), a.mat("part", *FRICTION))
    return a.root


def _spawn_elbow(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, iterations=32, ang_damp=0.3, com=ELBOW_COM)
    _draw(a, prim_path, pieces_of(spec), _steel(a), a.mat("part", *FRICTION), patch=PAD_PATCH)
    return a.root


def _spawn_gasket(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, iterations=32, ang_damp=0.5)
    _draw(a, prim_path, pieces_of(spec), _steel(a), a.mat("rubber", *GRIPPY), patch=PAD_PATCH)
    return a.root


def _spawn_loose(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    from pxr import UsdPhysics

    spec, a = _start(cfg, prim_path, translation, orientation, iterations=32, ang_damp=0.3)
    _draw(a, prim_path, pieces_of(spec), _steel(a), a.mat("part", *FRICTION), patch=PAD_PATCH)
    # Two parts joined by a pin or a thread run through each other (the bolt through its lug, the nut round the bolt):
    # they never collide with each other, joined or not.
    other = getattr(spec, "held", "") or getattr(spec, "swing", "") or getattr(spec, "bolt", "")
    if other:
        UsdPhysics.FilteredPairsAPI.Apply(a.root).CreateFilteredPairsRel().AddTarget(prim_path.rsplit("/", 1)[0] + "/" + other)
    return a.root


# -- joints ------------------------------------------------------------------------------------------------------------

def _joints() -> list:
    """Every joint the parts in the scene need: (name, kind, first part, second part)."""
    out = []
    for n, s in _SPECS.items():
        if n not in _PATHS:
            continue
        if isinstance(s, Half) and s.which == "swing" and s.held in _PATHS:
            out.append((f"{n}_hinge", "hinge", s.held, n))
        elif isinstance(s, Bolt) and s.swing in _PATHS:
            out.append((f"{n}_pivot", "pivot", s.swing, n))
        elif isinstance(s, Nut) and s.bolt in _PATHS:
            out.append((f"{n}_thread", "thread", s.bolt, n))
    return out


def _joint_path(j) -> str:
    return f"{_PATHS[j[2]]}/{j[0]}"


def _start_angle(j) -> float:
    """A hinge's opening or a pivot's swing out as the parts are first put down (degrees)."""
    q0, q1 = _SPECS[j[2]].quat, _SPECS[j[3]].quat
    return swing_open(q0, q1) if j[1] == "hinge" else (bolt_out(q0, q1) if j[1] == "pivot" else 0.0)


def _author(j) -> None:
    """Author one joint: disabled first, its frames set, enabled last."""
    from isaaclab.sim.utils.stage import get_current_stage
    from pxr import Gf, PhysxSchema, UsdPhysics

    name, kind, first, second = j
    stage = get_current_stage()
    path = _joint_path(j)
    pos0, pos1, rot0 = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), Gf.Quatf(1.0)
    if kind == "hinge":                    # the swing half turns about the pin; the joint's angle is minus the opening
        jt = UsdPhysics.RevoluteJoint.Define(stage, path)
        jt.CreateJointEnabledAttr().Set(False)
        jt.CreateAxisAttr().Set("Z")
        pos0 = pos1 = (HINGE_R, 0.0, 0.0)
        jt.CreateLowerLimitAttr().Set(float(-SWING_RANGE[1]))
        jt.CreateUpperLimitAttr().Set(float(-SWING_RANGE[0]))
    elif kind == "pivot":                  # the bolt turns about its pin; the joint's angle is minus its swing out
        jt = UsdPhysics.RevoluteJoint.Define(stage, path)
        jt.CreateJointEnabledAttr().Set(False)
        jt.CreateAxisAttr().Set("Z")
        pos0 = (PIVOT[0], PIVOT[1], 0.0)
        rot0 = Gf.Quatf(math.cos(-math.pi / 4), 0.0, 0.0, math.sin(-math.pi / 4))
        jt.CreateLowerLimitAttr().Set(float(-BOLT_RANGE[1]))
        jt.CreateUpperLimitAttr().Set(float(-BOLT_RANGE[0]))
    else:                                  # the thread: a plain joint, every axis locked but the turn and the slide along x
        jt = UsdPhysics.Joint.Define(stage, path)
        jt.CreateJointEnabledAttr().Set(False)
    jt.CreateBody0Rel().SetTargets([_PATHS[first]])
    jt.CreateBody1Rel().SetTargets([_PATHS[second]])
    jt.CreateLocalPos0Attr().Set(Gf.Vec3f(*(float(v) for v in pos0)))
    jt.CreateLocalRot0Attr().Set(rot0)
    jt.CreateLocalPos1Attr().Set(Gf.Vec3f(*(float(v) for v in pos1)))
    jt.CreateLocalRot1Attr().Set(Gf.Quatf(1.0))
    jt.CreateExcludeFromArticulationAttr().Set(True)
    jt.CreateCollisionEnabledAttr().Set(False)
    prim = jt.GetPrim()
    if kind in ("hinge", "pivot"):
        # Pin friction: a spring toward where the pin last slipped to (see _follow), which holds the part up to the
        # drag and no further. (A damping-only drive did not hold: the parts crept under their own weight.)
        stiff = (HINGE_DRAG if kind == "hinge" else PIVOT_DRAG) / SLIP
        drive = UsdPhysics.DriveAPI.Apply(prim, "angular")
        drive.CreateTypeAttr().Set("force")
        drive.CreateStiffnessAttr().Set(float(stiff))
        drive.CreateDampingAttr().Set(float(stiff) * 0.05)
        drive.CreateTargetPositionAttr().Set(float(-_start_angle(j)))
        drive.CreateMaxForceAttr().Set(1.0e3)
    else:
        for dof in ("transY", "transZ", "rotY", "rotZ"):
            limit = UsdPhysics.LimitAPI.Apply(prim, dof)          # low > high: locked
            limit.CreateLowAttr(1.0)
            limit.CreateHighAttr(-1.0)
        limit = UsdPhysics.LimitAPI.Apply(prim, "transX")
        limit.CreateLowAttr(float(S_RANGE[0]))
        limit.CreateHighAttr(float(S_RANGE[1]))
        turn = UsdPhysics.DriveAPI.Apply(prim, "rotX")            # thread friction (per degree a second)
        turn.CreateTypeAttr().Set("force")
        turn.CreateStiffnessAttr().Set(0.0)
        turn.CreateDampingAttr().Set(float(THREAD_DRAG) * math.pi / 180.0)
        turn.CreateTargetVelocityAttr().Set(0.0)
        turn.CreateMaxForceAttr().Set(1.0e6)
        slide = UsdPhysics.DriveAPI.Apply(prim, "transX")         # the thread's draw along the bolt
        slide.CreateTypeAttr().Set("force")
        slide.CreateStiffnessAttr().Set(float(THREAD_K))
        slide.CreateDampingAttr().Set(float(THREAD_DAMP))
        slide.CreateTargetPositionAttr().Set(float(S_START))
        slide.CreateMaxForceAttr().Set(float(THREAD_PULL))
    PhysxSchema.PhysxJointAPI.Apply(prim)
    jt.CreateJointEnabledAttr().Set(True)       # last write, after the frames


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


_SPAWNERS = {Outlet: _spawn_outlet, Elbow: _spawn_elbow, Gasket: _spawn_gasket, Half: _spawn_loose, Bolt: _spawn_loose, Nut: _spawn_loose}
_BOUNDS: dict = {}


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


_MECH: dict = {}                       # each joint's state, followed step by step
_WARNED: list = []


def _warn(text: str) -> None:
    if text not in _WARNED:
        _WARNED.append(text)
        print(f"[clampkit] {text}", file=sys.stderr, flush=True)


def _arm(environment) -> None:
    """Join the parts as the reset left them: the swing half on the hinge pin, the bolt on its pivot, the nut on the
    bolt's thread."""
    _MECH.clear()
    for j in _joints():
        _author(j)
        _MECH[j[0]] = ({"turns": 0.0, "phi": None, "target": S_START, "along": S_START, "past": 0.0} if j[1] == "thread"
                       else {"deg": _start_angle(j), "hold": _start_angle(j)})
    _follow(environment)


def thread_step(m: dict, phi: float, along: float) -> float:
    """Follow the nut through one step (pure). ``m``: the thread's record; ``phi``: the nut's turn on the bolt now
    (degrees); ``along``: where its bearing face is along the bolt now (m). Counts the turns, and returns where the
    thread now draws the nut to: PITCH nearer the pivot for every turn tightened, but never more than PRELOAD_MAX
    turns past where the nut is held up, and never off the bolt."""
    if m["phi"] is not None:
        m["turns"] -= ((phi - m["phi"] + 180.0) % 360.0 - 180.0) / 360.0
    m["phi"] = phi
    target = S_START - PITCH * m["turns"]
    target = min(S_RANGE[1], max(target, S_RANGE[0], along - PRELOAD_MAX * PITCH))
    m["turns"] = (S_START - target) / PITCH
    m["along"], m["past"] = along, (along - target) / PITCH
    return target


def pin_step(hold: float, deg: float) -> float:
    """Pin friction (pure): where the pin's spring is anchored after this step. It stays put while the pin is within
    SLIP degrees of it, and is dragged along SLIP behind once the pin has been forced further."""
    return hold if abs(deg - hold) <= SLIP else deg - math.copysign(SLIP, deg - hold)


def _follow(environment) -> None:
    """Follow the hinge, the bolt and the thread through this step, and set the thread's draw for the next."""
    from isaaclab.sim.utils.stage import get_current_stage
    from pxr import UsdPhysics

    for j in _joints():
        name, kind, first, second = j
        m = _MECH.get(name)
        if m is None:
            continue
        try:
            p0, q0 = _pose(environment, first)
            p1, q1 = _pose(environment, second)
            if kind in ("hinge", "pivot"):
                m["deg"] = swing_open(q0, q1) if kind == "hinge" else bolt_out(q0, q1)
                hold = pin_step(m["hold"], m["deg"])
                if abs(hold - m["hold"]) > 0.02:
                    m["hold"] = hold
                    prim = get_current_stage().GetPrimAtPath(_joint_path(j))
                    UsdPhysics.DriveAPI(prim, "angular").GetTargetPositionAttr().Set(float(-hold))
            else:
                target = thread_step(m, nut_turn(q0, q1), nut_along(p0, q0, p1))
                if abs(target - m["target"]) > 1e-6:
                    m["target"] = target
                    prim = get_current_stage().GetPrimAtPath(_joint_path(j))
                    UsdPhysics.DriveAPI(prim, "transX").GetTargetPositionAttr().Set(float(target))
        except Exception as err:                     # noqa: BLE001
            _warn(f"{name}: {err!r}")


def mechanism(name: str) -> dict:
    """A joint's state as followed since the last reset. A hinge or pivot: ``deg``. The thread: ``turns`` tightened
    since the start, ``along`` (the nut's bearing face from the pivot, m), ``target`` (where the thread draws it to),
    ``past`` (turns the nut has been turned past where it is held up)."""
    return dict(_MECH.get(name, {}))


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
    if getattr(scene, "_clampkit_patched", False):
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
    scene._clampkit_patched = True


def _patch_embodiment(module) -> None:
    cls = module.YamArenaEmbodiment
    if getattr(cls, "_clampkit_patched", False):
        return
    stock_step, stock_reset = cls._task_step, cls.reset

    def _task_step(self, *a, **k):
        _ENV["env"] = self._env
        _follow(self._env)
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
            print(f"[clampkit] the joints were not re-made around the reset: {err!r}", file=sys.stderr, flush=True)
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
    cls._clampkit_patched = True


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
