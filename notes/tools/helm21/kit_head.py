"""Parts for the bike-helmet task: a polystyrene head form on a block, a child's bicycle helmet, and its chin strap
with a side-release buckle.

What a task file can list in ``OBJECTS`` (all are Box subclasses so the loader accepts them):

``Head``    Fixed. A wood block with a polystyrene mannequin head pinned and glued on top, facing the robot. Its ``pos``
            is the point on the table under the middle of the block; x runs away from the robot (the face looks along
            -x), y to the robot's left, z up.
``Helmet``  Free. The helmet's shell and foam liner (one rigid body with real vent slots), its fit band, and under each
            ear the stiff Y of its side straps ending in the divider the chin strap hangs from. Its ``pos`` is the middle
            of its rim plane; its axes are the head's when it sits on the head facing forward.
``Post``    Fixed. The stand the helmet starts on: a length of square post on end. Its ``pos`` is the point on the table
            under its middle.
``Link``    One 15 mm piece of chin-strap webbing, free; jointed end to end (free to bend, limited in twist), the
            first to a strap divider and the last to a buckle half. Its ``pos`` is its middle; its x runs along it,
            its z through the webbing.
``Half``    One half of the buckle (``kind`` "socket" or "plug"), free. Its ``pos`` is the middle of the part that is
            held; its x points toward the other half, its z through its thickness.
``Prong``   One of the plug's two sprung prongs, free, on a slide across the plug with a spring.

Every shape is built from numbers in NumPy when the task file is read, so the same numbers serve the scene, the
scoring and the offline checks. Isaac Sim is reached only when the scene is built.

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

# -- the head form and its block (m) -------------------------------------------------------------------------------------
BLOCK = (0.089, 0.089, 0.060)     # the block: a piece of 4x4 post (89 x 89 mm actual), 60 mm long, on end grain
RISE = BLOCK[2]
# The head: (height above the block, half-width, front, back) of oval sections; "front" is toward the face. Estimates
# for a 28 cm polystyrene wig head, 53.4 cm round at the brow.
HEAD = ((0.000, 0.058, 0.050, -0.055), (0.050, 0.048, 0.045, -0.050), (0.080, 0.055, 0.060, -0.055),
        (0.095, 0.060, 0.085, -0.062), (0.120, 0.065, 0.090, -0.070), (0.150, 0.072, 0.095, -0.085),
        (0.190, 0.076, 0.092, -0.095), (0.230, 0.072, 0.078, -0.090), (0.260, 0.055, 0.050, -0.065),
        (0.280, 0.012, 0.000, -0.020))
HEAD_H = HEAD[-1][0]
BROW = 0.185                      # the brow line above the block (where eyebrows would be on a head this size)
CHIN = (0.085, 0.085)             # the chin's point: forward of the head's axis, and above the block (its underside)
N_HEAD = 14
HEAD_MASS = 0.35

# -- the helmet (m): estimates for a child's in-mould helmet, size S ----------------------------------------------------------
A_OUT, B_OUT, C_OUT = 0.1225, 0.1050, 0.1300      # the shell's half-length, half-width and height above the rim plane
LINER = 0.025                                      # shell and foam together
A_IN, B_IN, C_IN = A_OUT - LINER, B_OUT - LINER, 0.0790
HELMET_MASS = 0.225
HELMET_C = -0.0015                                 # seated, the helmet's middle is this far forward (+) of the head's axis
RIM_UP = 0.203                                     # seated, the rim plane above the block: 18 mm above the brow line
DIVIDER = (0.005, 0.0880, -0.066)                  # each strap divider in the helmet's frame: back, out, below the rim plane
N_AZ, BANDS = 16, (0.0, 14.0, 30.0, 48.0, 66.0, 90.0)   # the dome as ring segments between these elevations (deg)
# vents: (band, segment) cells left open. Segment 0 starts at the helmet's front; segments run round to its left.
VENTS = {(1, 13), (1, 14), (1, 15), (1, 1), (1, 2), (1, 3), (1, 7), (1, 8), (1, 9), (3, 3), (3, 4), (3, 5), (3, 11), (3, 12), (3, 13), (2, 0), (2, 8), (3, 0), (3, 8)}

# -- the chin strap and buckle (m): estimates for 15 mm webbing and its side-release buckle --------------------------------------
WEB_W, WEB_T = 0.015, 0.0012
PITCH, LINKS = 0.015, 10                           # each side's chin strap: 10 pieces of 15 mm
LINK_R = 0.0022                                    # a piece collides as a round-ended bar this thick
LINK_MASS, LINK_INERTIA = 0.0002, 0.004            # kg: what a piece weighs, and the mass the solver is given
TWIST = 15.0                                       # deg of twist each joint of the strap allows
UNTWIST = 0.002                                    # N m/rad with which each joint untwists (an estimate for 15 mm webbing)
SOCKET = (0.030, 0.021, 0.0095)                    # the socket half: long, wide, thick
WALL = 0.002
FLARE, FLARE_IN = 0.0015, 0.0025                    # the socket's mouth: its inner edges bevelled this much, this deep
CAV_W, CAV_T, CAV_D = SOCKET[1] - 2 * WALL, SOCKET[2] - 2 * WALL, 0.020
WIN = (0.008, 0.016)                               # the side windows: from, to (depth from the socket's mouth)
PLUG_BODY = (0.022, 0.021, 0.0095)                 # the plug's body, the part that is held
TONGUE = (0.018, 0.0050, 0.0045)                   # its middle guide: long, wide, thick
PRONG = (0.017, 0.0026, 0.0045)                    # each prong: long, wide, thick
PRONG_Y = CAV_W / 2 - 0.0003 - PRONG[1] / 2        # a prong's middle from the plug's centre line
BARB, BARB_FROM, BARB_LEN, BARB_RAMP = 0.0015, 0.0083, 0.0040, 0.0021   # barb height; its square back face's depth when mated
TRAVEL = 0.0019                                    # how far a prong can be pressed in
SPRING = 1450.0                                    # N/m on each prong: about 5 N to push the plug home (an estimate)
HALF_MASS, HALF_INERTIA = 0.0030, 0.010            # kg: a buckle half's weight, and the mass the solver is given
PRONG_INERTIA = 0.002
MATE = PLUG_BODY[0] / 2 + SOCKET[0] / 2            # mated: the two halves' origins are this far apart
BAR = 0.002                                        # the strap leaves each half this far inside its outer end

POST = (0.089, 0.089, 0.135)       # the helmet's stand: a 135 mm length of the same post, on end
FOAM, WOODC, SHELL, LINERC, WEB, BUCKLE = (0.95, 0.95, 0.93), (0.78, 0.64, 0.46), (0.15, 0.45, 0.80), (0.20, 0.20, 0.22), \
    (0.12, 0.12, 0.13), (0.10, 0.10, 0.10)
FRICTION = (0.8, 0.7)             # webbing against the grippers' rubber and the rest (estimates)
SMOOTH = (0.45, 0.35)             # the head's foam and the helmet's shell and pads (estimates)
SLICK = (0.30, 0.25)              # buckle plastic on buckle plastic (an estimate)
PAD_PATCH = 0.003
PALM_BACK = 0.065
FINGER_THICK = 0.012


# -- geometry (pure) -------------------------------------------------------------------------------------------------
