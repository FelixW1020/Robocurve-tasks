"""doorkit: a full-size bench section of a dry-van trailer's rear door with one cam-action lock rod, for yam_arena
task files.

    import pathlib, sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from doorkit import Door, Rod, Handle, Keeper, on_reset, on_step

Frames. The fixture's own frame has its origin on the table under the lock rod's axis, in the plane of the door's
outer face: x runs into the door (away from the robot), y to the robot's left, z up. The rod's axis is ``ROD_OFF``
in front of the door's face (at -x).

- :class:`Door`: everything that is fixed: the door panel section, the sill under it, the neighbouring door's edge
  with its own (locked) rod, the cam's keeper on the sill, the pipe guides and the hasp. ``pos`` is the fixture's origin.
- :class:`Rod`: the lock rod (a pipe) with its cam at the lower end and the handle's hub, one rigid part turning in
  the fixture about the pipe's axis. ``pos`` is the point of the axis on the table. Locked, its axes are the
  fixture's; unlocking turns it about -z (``theta`` degrees, + is unlocked).
- :class:`Handle`: the handle, pinned to the rod's hub so that it can be lifted (``lift`` degrees, + is up). ``pos``
  is the pin. Locked and down, its axes are the fixture's and it lies along -y.
- :class:`Keeper`: the hasp's flip keeper, a plate on a pin that stands out of the hasp above the handle's seat.
  ``pos`` is the pin. Down (``flip`` 0) it hangs over the seated handle; flipped up and over (``FLIP_OPEN``) it leans
  on its stop.

What holds what is contact: the handle sits in the hasp's seat behind a lip, the keeper hangs over it, the cam's two
prongs go either side of the keeper pin on the sill. One thing is a force law set by the kit rather than a part: the
door seal's push-back, a torsion spring on the rod over its last ``SEAL_FROM`` degrees (see :func:`seal_torque`).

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

__all__ = ["Door", "Handle", "Keeper", "KitState", "Rod", "angles", "cam_engaged", "door_pieces", "env",
           "finger_points", "grip_pose", "gripper_points", "handle_pieces", "handle_pose", "install", "keeper_pieces",
           "keeper_pose", "on_reset", "on_step", "place", "rod_pieces", "rod_pose", "seal_torque", "to_local", "turn_z",
           "write_pose"]

IN = 0.0254
# -- the lock rod (m) ---------------------------------------------------------------------------------------------------
PIPE_R = 1.050 * IN / 2       # 3/4 in Schedule 40 pipe is 1.050 in outside (the pipe size the kit's listing names)
ROD_OFF = 0.035               # the pipe's axis in front of the door's face (an estimate)
ROD_Z = (0.018, 0.335)        # the cut length of pipe on the bench fixture, above the table
ROD_MASS = 0.55               # pipe, cam and hub (an estimate: 0.32 m of pipe at 1.7 kg/m)
# -- the handle ----------------------------------------------------------------------------------------------------------
Z_H = 0.160                   # the handle's middle above the table on this fixture
HUB_R = 0.030                 # the handle's pin, out from the pipe's axis (an estimate)
HANDLE_L = 14.0 * IN          # the handle's length (the kit's listing: "Handle length: 14\"")
BAR_BACK = 0.012              # ... of which this much is behind the pin
BAR_T = 0.010                 # the bar's thickness, across the door's face (an estimate)
BAR_H = 0.025                 # the bar's height (an estimate)
TIP_R = HUB_R + HANDLE_L - BAR_BACK      # the handle's tip, out from the pipe's axis
HANDLE_MASS = 0.45            # kg (an estimate)
LIFT_MAX = 30.0               # degrees the handle lifts on its pin (an estimate)
# -- the hasp ------------------------------------------------------------------------------------------------------------
HASP_W = 2.0 * IN             # the kit's listing: "Hasp dimensions: 5-1/8\" tall x 2\" wide"
HASP_TALL = 5.125 * IN
HASP_AT = 0.300               # the hasp's middle, out from the pipe's axis along the locked handle (an estimate)
HASP_Z = (Z_H - 0.050, Z_H - 0.050 + HASP_TALL)
BASE_X = -(ROD_OFF - BAR_T / 2)          # the hasp's face that the locked handle lies against
SLOT = 0.014                  # the seat's width, from that face to the lip (an estimate): the bar has 4 mm of play
LIP_T = 0.005                 # the lip's thickness (an estimate)
LIP_H = 0.012                 # the lip's height above the seat (an estimate)
SEAT_Z = Z_H - BAR_H / 2      # the seat's top: the bar's underside when it is down
SEAT_T = 0.006
# -- the hasp's flip keeper ----------------------------------------------------------------------------------------------
KEEP_UP = 0.060               # the keeper's pin above the handle's middle (an estimate)
KEEP_L = 0.045                # the keeper's length below its pin when it hangs (an estimate)
KEEP_STUB = 0.008             # ... and above it
KEEP_W = 0.028                # its width (an estimate)
KEEP_T = 0.006                # its thickness (an estimate)
TAB = 0.014                   # the finger tab at its free end stands this far out toward the robot (an estimate)
KEEP_MASS = 0.040             # kg (an estimate)
FLIP_OPEN = 205.0             # degrees: flipped up and over, the keeper leans on its stop 25 degrees past upright
# -- the cam and its keeper pin on the sill ---------------------------------------------------------------------------------
CAM_Z = (0.025, 0.035)        # the cam plate above the table
PRONG_IN = (0.020, 0.027)     # the cam's inner prong, radii from the pipe's axis (estimates)
PRONG_OUT = (0.035, 0.042)    # ... and its outer prong
PRONG_ARC = (-45.0, -5.0)     # the prongs run over these angles ahead of the handle (degrees, the way it locks)
PLATE_ARC = (-5.0, 40.0)      # the cam's plate behind them
PIN_AT = (0.031, -12.0)       # the keeper pin: radius from the pipe's axis, and angle from the locked handle's line
PIN_R = 0.003
PIN_Z = (0.012, 0.048)
CAM_IN = 25.0                 # the cam has hold of the pin when the rod is within this many degrees of locked
# -- the door's seal, as a spring on the rod ------------------------------------------------------------------------------
SEAL_FROM = 15.0              # degrees from locked at which the cam starts to draw the door onto its seal (an estimate)
SEAL_MAX = 0.40               # N m pushing the rod back at locked (an estimate; a loaded trailer door takes far more)
ROD_DRAG = 0.03               # N m of friction in the pipe guides (an estimate)
LIFT_DRAG = 0.01              # N m in the handle's pin (an estimate)
KEEP_DRAG = 0.0005            # N m in the keeper's pin (an estimate)
# -- the fixture -----------------------------------------------------------------------------------------------------------
PANEL_T = 0.018               # plywood
PANEL_Y = (-0.420, 0.070)     # the door section, from its cut edge to the seam between the two doors
PANEL_Z = (0.060, 0.340)
SILL_Z = 0.060                # the sill under the doors
SILL_X = 0.060
NEXT_Y = (0.076, 0.250)       # the neighbouring door's edge
NEXT_ROD_Y = 0.140            # ... and its own lock rod, locked, with its handle lying away along +y
GUIDE_Z = ((0.075, 0.113), (0.262, 0.300))     # the two pipe guides (the kit's "retainers", 1-1/2 in wide)

STEEL = (0.62, 0.64, 0.66)
ZINC = (0.74, 0.76, 0.78)
PLY = (0.86, 0.84, 0.78)
SILL = (0.33, 0.34, 0.36)
RED = (0.72, 0.10, 0.08)
FRICTION = (0.5, 0.4)         # steel on steel and on the grippers' rubber (estimates)
PAD_PATCH = 0.004
PALM_BACK = 0.065
FINGER_THICK = 0.012
N_SEG = 16


# -- shapes (pure): every piece is a set of points whose convex hull is the piece -----------------------------------------

def _ring(r: float, z: float, n: int = N_SEG, centre=(0.0, 0.0)) -> np.ndarray:
    t = 2 * math.pi * np.arange(n) / n
    return np.column_stack([centre[0] + r * np.cos(t), centre[1] + r * np.sin(t), np.full(n, z)])


def _solid(r: float, z0: float, z1: float, centre=(0.0, 0.0)) -> np.ndarray:
    return np.vstack([_ring(r, z0, centre=centre), _ring(r, z1, centre=centre)])


def _slab(lo, hi) -> np.ndarray:
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)


def _along(deg: float) -> np.ndarray:
    """The level direction ``deg`` degrees round from the locked handle's line (-y), the way the handle unlocks."""
    a = math.radians(deg)
    return np.array([-math.sin(a), -math.cos(a), 0.0])


def _sector(r0: float, r1: float, a0: float, a1: float, z0: float, z1: float, step: float = 10.0) -> list:
    """A flat ring sector about the pipe's axis as convex pieces (angles as in :func:`_along`)."""
    out = []
    n = max(1, int(math.ceil((a1 - a0) / step)))
    for k in range(n):
        b0, b1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        pts = [r * _along(b) + (0.0, 0.0, z) for b in (b0, b1) for r in (r0, r1) for z in (z0, z1)]
        out.append(np.array(pts))
    return out


def door_pieces() -> list:
    """The fixture as (points, colour, solid) pieces in its own frame."""
    out = [(_slab((0.0, PANEL_Y[0], PANEL_Z[0]), (PANEL_T, PANEL_Y[1], PANEL_Z[1])), PLY, True),          # the door
           (_slab((0.0, NEXT_Y[0], PANEL_Z[0]), (PANEL_T, NEXT_Y[1], PANEL_Z[1])), PLY, True),            # its neighbour
           (_slab((0.0, PANEL_Y[0], 0.0), (SILL_X, NEXT_Y[1], SILL_Z)), SILL, True),                      # the sill
           (_solid(PIPE_R, ROD_Z[0], ROD_Z[1], centre=(-ROD_OFF, NEXT_ROD_Y)), ZINC, True),                 # the next rod
           (_slab((-ROD_OFF - BAR_T / 2, NEXT_ROD_Y + 0.016, Z_H - BAR_H / 2),
                  (-ROD_OFF + BAR_T / 2, NEXT_Y[1], Z_H + BAR_H / 2)), ZINC, True)]                        # ... its handle
    for z0, z1 in GUIDE_Z:                                   # pipe guides: drawn, not solid (the rod turns inside them)
        for y in (0.0, NEXT_ROD_Y):
            out.append((_slab((-ROD_OFF - PIPE_R - 0.004, y - 0.020, z0), (0.0, y + 0.020, z1)), STEEL, False))
            out.append((_slab((-0.004, y - 2.0 * IN, z0), (0.0, y + 2.0 * IN, z1)), STEEL, False))
    # the hasp: its body, the seat the handle drops into, the lip in front of the seat, and the keeper's pin
    y0, y1 = -HASP_AT - HASP_W / 2, -HASP_AT + HASP_W / 2
    out += [(_slab((BASE_X, y0, HASP_Z[0]), (0.0, y1, HASP_Z[1])), ZINC, True),
            (_slab((BASE_X - SLOT - LIP_T, y0, SEAT_Z - SEAT_T), (BASE_X, y1, SEAT_Z)), ZINC, True),
            (_slab((BASE_X - SLOT - LIP_T, y0, SEAT_Z), (BASE_X - SLOT, y1, SEAT_Z + LIP_H)), ZINC, True),
            (_slab((-ROD_OFF - KEEP_T / 2 - 0.004, -HASP_AT - 0.004, Z_H + KEEP_UP - 0.004),
                   (BASE_X, -HASP_AT + 0.004, Z_H + KEEP_UP + 0.004)), STEEL, False)]
    # the cam's keeper on the sill: a pin between two plates
    pin = -ROD_OFF * np.array([1.0, 0.0, 0.0]) + PIN_AT[0] * _along(PIN_AT[1])
    out.append((_solid(PIN_R, PIN_Z[0], PIN_Z[1], centre=(pin[0], pin[1])), STEEL, True))
    for z0, z1 in ((PIN_Z[0] - 0.004, PIN_Z[0]), (PIN_Z[1], PIN_Z[1] + 0.004)):
        out.append((_slab((pin[0] - 0.008, pin[1] - 0.010, z0), (0.0, pin[1] + 0.010, z1)), STEEL, True))
    return out


def rod_pieces() -> list:
    """The rod in its own frame (origin: the point of its axis on the table): pipe, cam, hub."""
    out = [(_solid(PIPE_R, ROD_Z[0], ROD_Z[1]), ZINC)]
    out += [(p, STEEL) for p in _sector(PIPE_R - 0.002, PRONG_OUT[1], *PLATE_ARC, *CAM_Z)]
    out += [(p, STEEL) for p in _sector(*PRONG_IN, *PRONG_ARC, *CAM_Z)]
    out += [(p, STEEL) for p in _sector(*PRONG_OUT, *PRONG_ARC, *CAM_Z)]
    for z0, z1 in ((Z_H + BAR_H / 2 + 0.001, Z_H + BAR_H / 2 + 0.007), (Z_H - BAR_H / 2 - 0.007, Z_H - BAR_H / 2 - 0.001)):
        out.append((_slab((-0.009, -HUB_R - 0.012, z0), (0.009, 0.0, z1)), STEEL))                # the hub's two ears
    return out


def handle_pieces() -> list:
    """The handle in its own frame (origin: its pin; it lies along -y)."""
    return [(_slab((-BAR_T / 2, -(HANDLE_L - BAR_BACK), -BAR_H / 2), (BAR_T / 2, BAR_BACK, BAR_H / 2)), RED)]


def keeper_pieces() -> list:
    """The flip keeper in its own frame (origin: its pin; it hangs along -z), with its finger tab toward the robot."""
    return [(_slab((-KEEP_T / 2, -KEEP_W / 2, -KEEP_L), (KEEP_T / 2, KEEP_W / 2, KEEP_STUB)), STEEL),
            (_slab((-KEEP_T / 2 - TAB, -KEEP_W / 2, -KEEP_L), (-KEEP_T / 2, KEEP_W / 2, -KEEP_L + 0.006)), STEEL)]


def seal_torque(theta_deg: float) -> float:
    """The door seal's push-back on the rod (N m, the way that unlocks it) at ``theta_deg`` from locked."""
    t = float(theta_deg)
    if t >= SEAL_FROM:
        return 0.0
    return SEAL_MAX * (1.0 - max(t, -3.0) / SEAL_FROM)


def cam_engaged(theta_deg: float) -> bool:
    """The keeper pin on the sill is between the cam's two prongs."""
    return float(theta_deg) <= CAM_IN
