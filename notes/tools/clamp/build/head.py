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


