"""footkit: a folding manual wheelchair with flip-up footplates and a seated adult care manikin whose two lower legs
hang free at the knee, for yam_arena task files.

    import pathlib, sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from footkit import Chair, Leg, Manikin, Plate, on_reset, on_step

Frames (every part starts with its axes along the world's unless a ``quat`` is given: x away from the robot, y left,
z up). The chair and the manikin face the robot (-x).

- :class:`Chair`: the wheelchair, fixed in place (its wheel locks are on). ``pos`` is the point on the floor under the
  middle of the seat's front edge.
- :class:`Manikin`: the seated body without its lower legs, fixed. ``pos`` is the point midway between its knees.
- :class:`Leg`: one lower leg and foot, a loose rigid part. ``pos`` is the middle of its knee, where a hinge joins it
  to the body. The shank runs down its -z; the toes point along its -x. ``side`` is +1 for the leg on the +y side
  (the manikin's right), -1 for the other.
- :class:`Plate`: one footplate, a loose rigid part hinged to the chair along its outer edge. ``pos`` is the middle of
  that hinge line, level with the plate's top; folded down, the plate reaches from there toward the chair's middle
  and its top is level. ``side`` as for the legs.

All shapes are convex pieces built from point sets in NumPy when the task file is read (``*_pieces()``), so the same
numbers serve the scene, the scoring and the offline checks. Isaac Sim is reached only when the scene is built.

The structure follows the kits used by tasks already in this repository (Box subclasses so the loader accepts the
parts, custom spawners, hooks installed through ``sys.meta_path``, passive joints authored afresh at every reset).
"""

from __future__ import annotations

import importlib.abc
import importlib.util
import math
import sys
from dataclasses import dataclass, field

import numpy as np
from yam_arena.task_file import Box, ObjectState

__all__ = ["Chair", "KitState", "Leg", "Manikin", "Plate", "chair_pieces", "env", "finger_points", "foot_marks",
           "gripper_points", "install", "knee_lift", "leg_pieces", "leg_plate_gap", "manikin_pieces", "on_reset",
           "on_step", "place", "plate_lift", "plate_pieces", "rest_lift", "to_local", "turn_x", "turn_y", "write_pose"]

IN = 0.0254
# -- the wheelchair (m), in the Chair's frame: origin on the floor under the middle of the seat's front edge ----------
# From a maker's brochure for a standard folding manual wheelchair: seat 18 x 16 in, seat-to-floor 19.5 in, back 16 in,
# 8 in casters, 24 in rear wheels, 34 in deep without front riggings. Everything else here is an estimate.
SEAT_W, SEAT_D, SEAT_H = 18 * IN, 16 * IN, 19.5 * IN
BACK_H = 16 * IN
CASTER_R, WHEEL_R = 4 * IN, 12 * IN
RAIL_Y = SEAT_W / 2              # the side frames' tubes (an estimate: under the seat's edges)
TUBE = 0.011                     # radius of the frame's tubes (an estimate)
HANGER_TOP = (0.0, 0.46)         # the footrest hanger's upper end: x, z (estimates)
HANGER_FOOT = (-0.130, 0.185)    # ... and its lower end, where the footplate's extension tube goes down
# -- a footplate: composite, flip-up (sizes are estimates; a maker's parts list gives 6 x 6 in for its small plate) ------
PLATE_W = 6 * IN                 # from its hinge toward the chair's middle
PLATE_D = 6 * IN                 # front to back
PLATE_T = 0.012
PLATE_MASS = 0.25                # an estimate
PLATE_UP = 95.0                  # deg: folded up it leans this far from level, 5 degrees past upright, on a stop
PLATE_DRAG = 0.02                # N m of friction in its hinge (an estimate): pushed past upright it falls by itself
HINGE_Y = 0.200                  # the hinge line, out from the chair's middle
PLATE_TOP = 0.160                # the folded-down plate's top above the floor (the footrest's length is adjustable)
PLATE_X = -0.176                 # the middle of the plate, front to back
# -- the manikin: an adult care manikin 58 in tall (the listed size); every size below is an estimate for that height ----
KNEE_Y = 0.110                   # each knee out from the midline
KNEE_X = -0.065                  # the knees are this far in front of the seat's front edge
KNEE_UP = 0.055                  # ... and this far above the seat (half the thigh's thickness)
# -- a lower leg, in the Leg's frame: origin at the knee, shank down -z, toes toward -x -------------------------------
SOLE_DOWN = 0.395                # knee to sole
ANKLE_H = 0.055                  # middle of the ankle above the sole
SHANK = SOLE_DOWN - ANKLE_H      # knee to the middle of the ankle
SOLE = -SOLE_DOWN
FOOT_L = 0.222                   # heel's back to the tip of the toes
FOOT_W = 0.084
HEEL_BACK = 0.044                # the heel's back is this far behind the shank's axis
TOE_X = HEEL_BACK - FOOT_L
LEG_MASS = 0.78                  # lower leg and foot: an estimate, 6.1 percent of the manikin's listed 28 lb
KNEE_R = 0.050
# the foot's sections: distance from the heel's back, half width, underside and top above the sole
FOOT_SECTIONS = ((0.000, 0.019, 0.008, 0.046), (0.017, 0.030, 0.000, 0.062), (0.055, 0.033, 0.000, 0.081),
                 (0.094, 0.037, 0.000, 0.062), (0.145, 0.042, 0.000, 0.043), (0.179, 0.042, 0.000, 0.031),
                 (0.208, 0.034, 0.001, 0.024), (0.222, 0.020, 0.005, 0.018))
# the shank's sections: z below the knee, radius
SHANK_SECTIONS = ((0.000, 0.050), (-0.080, 0.053), (-0.180, 0.045), (-0.270, 0.034), (-0.325, 0.031))
KNEE_FREE = (-20.0, 85.0)        # deg the lower leg can swing back past hanging, and forward (nearly straight)
KNEE_DRAG = 0.05                 # N m of friction in the knee (an estimate): the leg hangs, and swings when let go
HEEL_MID = 0.030                 # the middle of the heel's pad, forward of the heel's back
FOOT_MID = FOOT_L / 2            # the middle of the foot

SKIN, GOWN, HAIR = (0.84, 0.68, 0.58), (0.62, 0.76, 0.80), (0.55, 0.55, 0.56)
STEEL, BLACK, TYRE, GREY = (0.70, 0.71, 0.73), (0.10, 0.10, 0.11), (0.16, 0.16, 0.17), (0.45, 0.46, 0.48)
FRICTION = (0.7, 0.6)            # vinyl skin and composite against the grippers' rubber, and against each other
PALM_BACK = 0.065
FINGER_THICK = 0.012
N_RING = 12


# -- shapes (pure): every piece is a set of points whose convex hull is the piece -----------------------------------------

def _foot_ring(s: float, hw: float, bot: float, top: float) -> np.ndarray:
    """A foot section in the y-z plane: round on top, flatter underneath."""
    zc = bot + 0.45 * (top - bot)
    t = 2 * math.pi * (np.arange(N_RING) + 0.5) / N_RING
    z = np.where(np.sin(t) >= 0, zc + (top - zc) * np.sin(t), zc - (zc - bot) * np.abs(np.sin(t)) ** 0.55)
    return np.column_stack([np.full(N_RING, HEEL_BACK - s), hw * np.cos(t), SOLE + z])


def _disc(centre, r: float, axis: str = "z", ry: float | None = None, n: int = N_RING) -> np.ndarray:
    """A ring of points: radius ``r`` (``ry`` across, for an oval) round ``centre``, facing along ``axis``."""
    t = 2 * math.pi * np.arange(n) / n
    a, b = r * np.cos(t), (r if ry is None else ry) * np.sin(t)
    zero = np.zeros(n)
    cols = {"z": (a, b, zero), "x": (zero, a, b), "y": (a, zero, b)}[axis]
    return np.column_stack(cols) + np.asarray(centre, float)


def _rod(p0, p1, r0: float, r1: float | None = None) -> np.ndarray:
    """A round bar from ``p0`` to ``p1``."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    u = np.cross(d, (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0))
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    t = 2 * math.pi * np.arange(8) / 8
    ring = np.cos(t)[:, None] * u + np.sin(t)[:, None] * v
    return np.vstack([p0 + r0 * ring, p1 + (r0 if r1 is None else r1) * ring])


def _slab(lo, hi) -> np.ndarray:
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)


def leg_pieces() -> list:
    """A lower leg and foot: (points, colour) pieces in the Leg's frame."""
    out = []
    rings = [_disc((0.0, 0.0, z), r) for z, r in SHANK_SECTIONS]
    out += [(np.vstack(pair), SKIN) for pair in zip(rings, rings[1:])]
    knee = [_disc((0.0, 0.0, z), r) for z, r in ((-0.040, 0.030), (-0.020, 0.046), (0.0, KNEE_R), (0.020, 0.046), (0.040, 0.030))]
    out.append((np.vstack(knee[:3]), SKIN))
    out.append((np.vstack(knee[2:]), SKIN))
    foot = [_foot_ring(*sec) for sec in FOOT_SECTIONS]
    out += [(np.vstack(pair), SKIN) for pair in zip(foot, foot[1:])]
    return out


def plate_pieces(side: float = 1.0) -> list:
    """A footplate in its own frame: a slab from the hinge line (y 0) toward the chair's middle, top at z 0."""
    y0, y1 = sorted((0.0, -side * PLATE_W))
    return [(_slab((-PLATE_D / 2, y0, -PLATE_T), (PLATE_D / 2, y1, 0.0)), BLACK)]


def knee_in_chair(side: float = 0.0) -> np.ndarray:
    """A knee's middle (or the point midway between the knees) in the Chair's frame."""
    return np.array([KNEE_X, side * KNEE_Y, SEAT_H + KNEE_UP])


def hinge_in_chair(side: float) -> np.ndarray:
    """The middle of a plate's hinge line, level with the folded-down plate's top, in the Chair's frame."""
    return np.array([PLATE_X, side * HINGE_Y, PLATE_TOP])


def chair_pieces() -> list:
    """The wheelchair in the Chair's frame: (points, colour, collides) pieces. Only the parts near the feet collide."""
    out = []
    for s in (-1.0, 1.0):
        y = s * RAIL_Y
        out.append((_rod((0.0, y, SEAT_H - 0.010), (SEAT_D, y, SEAT_H - 0.010), TUBE), STEEL, False))          # seat rail
        out.append((_rod((0.0, y, 0.235), (0.0, y, 0.700), TUBE), STEEL, True))                                # front post
        out.append((_rod((SEAT_D + 0.015, y, 0.305), (SEAT_D + 0.015, y, 0.930), TUBE), STEEL, False))         # back cane
        out.append((_rod((SEAT_D + 0.015, y, 0.930), (SEAT_D + 0.110, y, 0.930), 0.015), BLACK, False))        # push handle
        out.append((_rod((0.0, y, 0.300), (SEAT_D + 0.015, y, 0.300), TUBE), STEEL, False))                    # lower rail
        out.append((_rod((0.0, y, 0.700), (0.330, y, 0.700), TUBE), STEEL, False))                             # armrest tube
        out.append((_rod((0.330, y, 0.700), (SEAT_D + 0.015, y, 0.600), TUBE), STEEL, False))
        out.append((_slab((0.040, y - 0.025, 0.705), (0.300, y + 0.025, 0.740)), BLACK, False))                # armrest pad
        out.append((_rod((0.0, y, 0.235), (0.045, y, CASTER_R + 0.010), 0.009), STEEL, True))                  # caster fork
        out.append((np.vstack([_disc((0.045, y - 0.015, CASTER_R), CASTER_R, "y", n=16),
                               _disc((0.045, y + 0.015, CASTER_R), CASTER_R, "y", n=16)]), GREY, True))        # caster
        wy = s * (RAIL_Y + 0.055)
        hub = np.array([SEAT_D + 0.030, wy, WHEEL_R])
        n = 20
        for k in range(n):                                                                                       # tyre and rim
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            pts = [hub + (r * math.cos(a), dy, r * math.sin(a)) for a in (a0, a1) for r in (WHEEL_R - 0.030, WHEEL_R)
                   for dy in (-0.014, 0.014)]
            out.append((np.array(pts), TYRE, False))
            rim = [hub + (r * math.cos(a), s * 0.040 + dy, r * math.sin(a)) for a in (a0, a1)
                   for r in (0.262, 0.274) for dy in (-0.006, 0.006)]
            out.append((np.array(rim), STEEL, False))                                                            # handrim
        for k in range(8):                                                                                       # spokes
            a = 2 * math.pi * k / 8
            out.append((_rod(hub, hub + ((WHEEL_R - 0.030) * math.cos(a), 0.0, (WHEEL_R - 0.030) * math.sin(a)), 0.004), STEEL, False))
        out.append((_rod(hub - (0.0, 0.03, 0.0), hub + (0.0, 0.03, 0.0), 0.022), GREY, False))                 # hub
        out.append((_rod((SEAT_D + 0.015, y, 0.305), hub, TUBE), STEEL, False))                                # axle plate
        # the footrest: hanger tube, extension tube, and the bracket that carries the plate's hinge
        top, foot = (HANGER_TOP[0], y, HANGER_TOP[1]), (HANGER_FOOT[0], y, HANGER_FOOT[1])
        out.append((_rod(top, foot, TUBE), STEEL, True))
        out.append((_rod(foot, (HANGER_FOOT[0], y, PLATE_TOP - 0.006), 0.009), STEEL, True))
        out.append((_slab((HANGER_FOOT[0] - 0.012, min(y, s * HINGE_Y), PLATE_TOP - 0.020),
                          (HANGER_FOOT[0] + 0.012, max(y, s * HINGE_Y), PLATE_TOP - 0.013)), STEEL, False))
    out.append((_slab((0.0, -RAIL_Y, SEAT_H - 0.012), (SEAT_D, RAIL_Y, SEAT_H)), BLACK, True))                  # seat sling
    out.append((_slab((SEAT_D + 0.010, -RAIL_Y, SEAT_H + 0.030), (SEAT_D + 0.020, RAIL_Y, SEAT_H + BACK_H)), BLACK, False))  # back
    for s in (-1.0, 1.0):                                                                                        # cross-brace
        out.append((_rod((0.200, s * RAIL_Y, SEAT_H - 0.010), (0.200, -s * RAIL_Y, 0.300), 0.009), STEEL, False))
    return out


def manikin_pieces() -> list:
    """The seated body without its lower legs, in the Manikin's frame (origin midway between the knees):
    (points, colour, collides) pieces."""
    out = []
    hip_x = 0.400
    mid = np.array([hip_x - 0.015, 0.0, 0.0])
    for s in (-1.0, 1.0):                                    # each thigh stops just short of its knee
        out.append((np.vstack([_disc((KNEE_R + 0.004, s * KNEE_Y, 0.0), KNEE_R, "x"),
                               _disc((hip_x, s * 0.090, 0.008), 0.063, "x")]), GOWN, True))
    levels = [(-0.050, 0.095, 0.165), (0.100, 0.090, 0.150), (0.300, 0.088, 0.160), (0.420, 0.075, 0.170), (0.465, 0.050, 0.095)]
    rings = [_disc(mid + (0.0, 0.0, z), a, "z", b) for z, a, b in levels]
    out += [(np.vstack(pair), GOWN, False) for pair in zip(rings, rings[1:])]
    out.append((np.vstack([_disc(mid + (0.0, 0.0, 0.455), 0.045), _disc(mid + (0.0, 0.0, 0.530), 0.045)]), SKIN, False))   # neck
    head = mid + (-0.012, 0.0, 0.630)
    hr = [(-0.105, 0.040, 0.036), (-0.070, 0.086, 0.070), (0.000, 0.100, 0.078), (0.060, 0.088, 0.070), (0.100, 0.045, 0.038)]
    rings = [_disc(head + (0.0, 0.0, z), a, "z", b) for z, a, b in hr]
    out += [(np.vstack(pair), SKIN if i < 2 else HAIR, False) for i, pair in enumerate(zip(rings, rings[1:]))]
    for s in (-1.0, 1.0):                                    # arms: shoulder to elbow to a hand on the thigh
        sh = mid + (0.0, s * 0.185, 0.410)
        el = mid + (-0.030, s * 0.180, 0.170)
        hand = mid + (-0.250, s * 0.085, 0.085)
        out.append((_rod(sh, el, 0.038, 0.033), GOWN, False))
        out.append((_rod(el, hand, 0.032, 0.025), SKIN, False))
        out.append((_rod(hand, hand + (-0.060, 0.0, -0.008), 0.028, 0.020), SKIN, False))
    return out


def turn_y(angle: float) -> tuple:
    """Quaternion (xyzw) of a turn of ``angle`` rad about y."""
    return (0.0, math.sin(angle / 2), 0.0, math.cos(angle / 2))


def turn_x(angle: float) -> tuple:
    """Quaternion (xyzw) of a turn of ``angle`` rad about x."""
    return (math.sin(angle / 2), 0.0, 0.0, math.cos(angle / 2))


def plate_quat(side: float, lift_deg: float) -> tuple:
    """A plate's attitude when it is lifted ``lift_deg`` from level (0 folded down, ``PLATE_UP`` folded up)."""
    return turn_x(-side * math.radians(lift_deg))


