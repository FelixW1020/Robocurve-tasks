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

def hull_faces(points: np.ndarray, eps: float = 1e-7) -> list:
    """The faces of the convex hull of ``points`` (4 to about 40 of them): each a list of point indices, wound
    counter-clockwise seen from outside. Brute force over triples; coplanar triangles are merged into one polygon."""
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
                if size < 1e-12:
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


def _rotation(q) -> np.ndarray:
    x, y, z, w = (float(v) for v in q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def place(pos, quat, local) -> np.ndarray:
    """A point (or points) given in a part's own frame, in the world."""
    return np.asarray(pos, float) + np.asarray(local, float) @ _rotation(quat).T


def to_local(point, pos, quat) -> np.ndarray:
    """A world point (or points) in a part's own frame."""
    return (np.asarray(point, float) - np.asarray(pos, float)) @ _rotation(quat)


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


def segment_distance(p, a, b) -> float:
    p, a, b = (np.asarray(v, float) for v in (p, a, b))
    ab = b - a
    t = float(np.clip((p - a) @ ab / max(float(ab @ ab), 1e-12), 0.0, 1.0))
    return float(np.linalg.norm(p - (a + t * ab)))


def _rz(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _slab(lo, hi) -> np.ndarray:
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)


def head_ring(z: float, hw: float, xf: float, xb: float, n: int = N_HEAD) -> np.ndarray:
    """One oval section of the head in the Head's frame (the face looks along -x)."""
    cx, a = (xf + xb) / 2, (xf - xb) / 2
    t = 2 * math.pi * (np.arange(n) + 0.5) / n
    return np.column_stack([-(cx + a * np.cos(t)), hw * np.sin(t), np.full(n, RISE + z)])


def head_pieces() -> list:
    """The block and the head: (points, colour) convex pieces in the Head's frame."""
    out = [(_slab((-BLOCK[0] / 2, -BLOCK[1] / 2, 0.0), (BLOCK[0] / 2, BLOCK[1] / 2, RISE)), WOODC)]
    for lo, hi in zip(HEAD[:-1], HEAD[1:]):
        out.append((np.vstack([head_ring(*lo), head_ring(*hi)]), FOAM))
    return out


def post_pieces() -> list:
    return [(_slab((-POST[0] / 2, -POST[1] / 2, 0.0), (POST[0] / 2, POST[1] / 2, POST[2])), WOODC)]


def on_post(post_pos) -> tuple:
    """The helmet's pose resting on the stand: its liner on the post's four top corners."""
    drop = C_IN * math.sqrt(max(0.0, 1.0 - (POST[0] / 2 / A_IN) ** 2 - (POST[1] / 2 / B_IN) ** 2))
    return np.asarray(post_pos, float) + np.array([0.0, 0.0, POST[2] - drop + 0.001]), (0.0, 0.0, 0.0, 1.0)


def helmet_points() -> np.ndarray:
    """Points over the helmet's shell (Helmet's frame), for distance checks."""
    return np.vstack([pts for _, _, pts in helmet_cells()])


def twist_between(q0, q1, start=None) -> float:
    """Degrees of twist about its own length between two neighbouring pieces of a strap (or its holder and the first
    piece, with ``start`` the piece's starting rotation in the holder's frame)."""
    r0 = _rotation(q0) if start is None else _rotation(q0) @ np.asarray(start, float)
    rel = r0.T @ _rotation(q1)
    x, y, z, w = _quat(rel)
    return math.degrees(2.0 * math.atan2(x, w if abs(w) > 1e-9 else 1e-9)) if w >= 0 else math.degrees(2.0 * math.atan2(-x, -w))


def head_points(n: int = 24) -> np.ndarray:
    """Points over the head's surface (Head's frame), for distance checks."""
    return np.vstack([head_ring(*s, n=n) for s in HEAD])


def chin_point() -> np.ndarray:
    """The underside of the chin's point, in the Head's frame."""
    return np.array([-CHIN[0], 0.0, RISE + CHIN[1]])


def brow_front() -> np.ndarray:
    """The middle of the brow line at the front of the head, in the Head's frame."""
    lo, hi = HEAD[5], HEAD[6]
    f = (BROW - lo[0]) / (hi[0] - lo[0])
    return np.array([-(lo[2] + f * (hi[2] - lo[2])), 0.0, RISE + BROW])


def _dome(a: float, b: float, c: float, el: float, az: float) -> np.ndarray:
    """A point of a half-ellipsoid dome: azimuth from the helmet's front (-x) round to its left (+y), elevation up."""
    e, t = math.radians(el), az
    return np.array([-a * math.cos(e) * math.cos(t), b * math.cos(e) * math.sin(t), c * math.sin(e)])


def helmet_cells() -> list:
    """(band, segment, points) for every solid cell of the helmet's dome, in the Helmet's frame."""
    out = []
    step = 2 * math.pi / N_AZ
    for bi, (e0, e1) in enumerate(zip(BANDS[:-1], BANDS[1:])):
        for k in range(N_AZ):
            if (bi, k) in VENTS:
                continue
            az0, az1 = (k - 0.5) * step, (k + 0.5) * step
            pts = [_dome(*dims, e, az) for dims in ((A_OUT, B_OUT, C_OUT), (A_IN, B_IN, C_IN)) for e in (e0, e1) for az in (az0, az1)]
            out.append((bi, k, np.array(pts)))
    return out


def helmet_pieces() -> list:
    """The helmet: shell-and-liner cells, the fit band inside its rim, and the two stiff strap Ys."""
    out = [(pts, SHELL) for _, _, pts in helmet_cells()]
    # the fit band: a ring of pads 4 mm proud of the liner just above the rim plane, leaving the head 2 to 3 mm
    step = 2 * math.pi / N_AZ
    for k in range(N_AZ):
        az0, az1 = (k - 0.5) * step, (k + 0.5) * step
        pts = [_dome(a, b, C_IN, e, az) for (a, b) in ((A_IN, B_IN), (A_IN - 0.004, B_IN - 0.0025)) for e in (0.0, 9.0) for az in (az0, az1)]
        out.append((np.array(pts), LINERC))
    for s in (-1.0, 1.0):                       # the Y of the side straps: a thin stiff tab down to the divider
        d = np.array([DIVIDER[0], s * DIVIDER[1], DIVIDER[2]])
        out.append((_slab((d[0] - 0.012, d[1] - 0.001, d[2]), (d[0] + 0.012, d[1] + 0.001, 0.004)), WEB))
    return out


def divider(side: float) -> np.ndarray:
    """A strap divider (where the chin strap starts) in the Helmet's frame; ``side`` +1 is the helmet's left (+y)."""
    return np.array([DIVIDER[0], side * DIVIDER[1], DIVIDER[2]])


def seated_pose(head_pos) -> tuple:
    """Where the helmet's origin is when it sits level on the head, facing forward."""
    return np.asarray(head_pos, float) + np.array([-HELMET_C, 0.0, RISE + RIM_UP]), (0.0, 0.0, 0.0, 1.0)


def socket_pieces() -> list:
    """The socket half in its own frame (x toward the plug; its mouth is at x = +SOCKET[0]/2). The mouth's inner edges
    are bevelled by FLARE over the last FLARE_IN, as moulded sockets are."""
    L, W, T = SOCKET
    m = L / 2
    out = [(_slab((-m, -W / 2, -CAV_T / 2), (m - CAV_D, W / 2, CAV_T / 2)), BUCKLE)]
    for s in (-1.0, 1.0):                                   # top and bottom plates
        pts = [(x, y, s * z) for y in (-W / 2, W / 2) for (x, z) in ((-m, CAV_T / 2), (-m, T / 2), (m, T / 2), (m, CAV_T / 2 + FLARE), (m - FLARE_IN, CAV_T / 2))]
        out.append((np.array(pts), BUCKLE))
    for s in (-1.0, 1.0):
        front = [(x, s * y, z) for z in (-CAV_T / 2 - FLARE, CAV_T / 2 + FLARE) for (x, y) in ((m - WIN[0], CAV_W / 2), (m - WIN[0], W / 2), (m, W / 2), (m, CAV_W / 2 + FLARE), (m - FLARE_IN, CAV_W / 2))]
        out.append((np.array(front), BUCKLE))               # front of the side wall
        y0, y1 = sorted((s * CAV_W / 2, s * W / 2))
        out.append((_slab((m - CAV_D, y0, -CAV_T / 2), (m - WIN[1], y1, CAV_T / 2)), BUCKLE))  # behind the window
    return out


def plug_pieces() -> list:
    """The plug's body and middle guide in its own frame (x toward the socket; the body's front face at x = +PLUG_BODY[0]/2)."""
    L, W, T = PLUG_BODY
    f = L / 2
    tl, tw, tt = TONGUE
    tip = np.array([[f + tl, y, z] for y in (-tw / 2 + 0.0008, tw / 2 - 0.0008) for z in (-0.0010, 0.0010)])
    root = np.array([[x, y, z] for x in (f, f + tl - 0.004) for y in (-tw / 2, tw / 2) for z in (-tt / 2, tt / 2)])
    return [(_slab((-f, -W / 2, -T / 2), (f, W / 2, T / 2)), BUCKLE), (np.vstack([root, tip]), BUCKLE)]


def prong_pieces(side: float) -> list:
    """One prong in its own frame: its origin is on the plug's front face at the prong's middle line; x toward the
    socket; ``side`` +1 is the prong on the plug's +y side (its barb points to +y)."""
    pl, pw, pt = PRONG
    bar = np.array([[x, y, z] for x in (0.0, pl - 0.005) for y in (-pw / 2, pw / 2) for z in (-pt / 2, pt / 2)])
    tip = np.array([[pl, y, z] for y in (-pw / 2, side * (pw / 2 - 0.0016)) for z in (-0.0010, 0.0010)])
    o = side * pw / 2                                   # the outer face
    b0, b1 = BARB_FROM, BARB_FROM + BARB_LEN            # the barb: square at the back, ramped at the front
    barb = np.array([[x, y, z] for (x, y) in ((b0, o - side * 0.0005), (b0, o + side * BARB), (b1, o + side * BARB), (b1 + BARB_RAMP, o), (b1 + BARB_RAMP, o - side * 0.0005))
                     for z in (-pt / 2, pt / 2)])
    return [(np.vstack([bar, tip]), BUCKLE), (barb, BUCKLE)]


def prong_origin(side: float) -> np.ndarray:
    """A prong's origin in the plug's frame, at rest."""
    return np.array([PLUG_BODY[0] / 2, side * PRONG_Y, 0.0])


def strap_end(kind: str) -> np.ndarray:
    """Where the strap is fixed, in a half's frame."""
    L = SOCKET[0] if kind == "socket" else PLUG_BODY[0]
    return np.array([-L / 2 + BAR, 0.0, 0.0])


def hang_frame() -> np.ndarray:
    """A strap piece's (and a buckle half's) rotation when it hangs straight down beside the head: x down, y along
    the head (toward its back), z through the webbing."""
    return np.column_stack([(0.0, 0.0, -1.0), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0)])


def strap_start(anchor) -> tuple:
    """Start poses for one side's strap hanging straight down from ``anchor`` (world): the links' (pos, quat), then
    the half's pose for each kind."""
    a = np.asarray(anchor, float)
    q = _quat(hang_frame())
    links = [(a + np.array([0.0, 0.0, -(k + 0.5) * PITCH]), q) for k in range(LINKS)]
    end = a + np.array([0.0, 0.0, -LINKS * PITCH])
    halves = {kind: (end + np.array([0.0, 0.0, float(strap_end(kind)[0])]), q) for kind in ("socket", "plug")}
    return links, halves


def strap_on_table(anchor, side: float, table_z: float) -> tuple:
    """As ``strap_start``, for a strap longer than its anchor is high: it hangs to the table and the rest lies on the
    table, running away from the stand (toward +y for ``side`` +1). ``table_z`` is the table top (world)."""
    a = np.asarray(anchor, float)
    down = hang_frame()
    flat = np.column_stack([(0.0, side, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, -side)])
    lie = table_z + 0.0055                                   # a lying piece's middle above the table
    n_down = int((a[2] - lie) // PITCH)                      # whole pieces that hang
    corner = a + np.array([0.0, 0.0, -n_down * PITCH])
    links, out = [], np.array([0.0, side, 0.0])
    for k in range(LINKS):
        if k < n_down:
            links.append((a + np.array([0.0, 0.0, -(k + 0.5) * PITCH]), _quat(down)))
        elif k == n_down:                                    # the piece that reaches the table, slanting
            drop = corner[2] - lie
            run = math.sqrt(max(1e-9, PITCH ** 2 - drop ** 2))
            x = np.array([0.0, side * run, -drop]) / PITCH
            rot = np.column_stack([x, (1.0, 0.0, 0.0), np.cross(x, (1.0, 0.0, 0.0))])
            links.append((corner + x * PITCH / 2, _quat(rot)))
            last = corner + x * PITCH
        else:
            links.append((last + out * PITCH / 2, _quat(flat)))
            last = last + out * PITCH
    halves = {kind: (last - flat @ strap_end(kind), _quat(flat)) for kind in ("socket", "plug")}
    return links, halves


def mate_state(plug_pos, plug_quat, socket_pos, socket_quat) -> dict:
    """How the plug sits in the socket: ``depth`` (m) of the plug's front face past the socket's mouth (0 when mated,
    negative while still out), ``off`` (m) sideways and through the thickness, ``lean`` (deg) between their axes."""
    rs, rp = _rotation(socket_quat), _rotation(plug_quat)
    face = to_local(place(plug_pos, plug_quat, (PLUG_BODY[0] / 2, 0.0, 0.0)), socket_pos, socket_quat)
    lean = math.degrees(math.acos(max(-1.0, min(1.0, float(-(rs[:, 0] @ rp[:, 0]))))))
    return {"depth": float(SOCKET[0] / 2 - face[0]), "off": float(math.hypot(face[1], face[2])), "lean": lean}


def latched(plug_pos, plug_quat, socket_pos, socket_quat, prong_out: tuple) -> bool:
    """The buckle is fastened: the plug home in the socket within 1.5 mm, in line within 8 degrees, and both prongs
    sprung back out to within 0.5 mm of their rest places (their barbs in the socket's windows)."""
    m = mate_state(plug_pos, plug_quat, socket_pos, socket_quat)
    return bool(abs(m["depth"]) <= 0.0015 and m["off"] <= 0.0015 and m["lean"] <= 8.0 and all(abs(p) <= 0.0005 for p in prong_out))


def prong_pressed(prong_pos, plug_pos, plug_quat, side: float) -> float:
    """How far (m) a prong is pressed in from its rest place."""
    loc = to_local(prong_pos, plug_pos, plug_quat)
    return float(side * (side * PRONG_Y - loc[1]))


def helmet_fit(helmet_pos, helmet_quat, head_pos) -> dict:
    """Where the helmet is on the head: ``rim`` (m) of the front rim above the brow line, ``tilt`` (deg) of its rim
    plane from level, ``yaw`` (deg) of its front from the head's front, ``off`` (m) of its middle from where it sits."""
    r = _rotation(helmet_quat)
    front = place(helmet_pos, helmet_quat, (-A_OUT, 0.0, 0.0))
    brow = np.asarray(head_pos, float) + brow_front()
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, float(r[2, 2])))))
    fwd = -r[:, 0]
    yaw = math.degrees(math.atan2(float(fwd[1]), float(-fwd[0])))
    seat, _ = seated_pose(head_pos)
    return {"rim": float(front[2] - brow[2]), "tilt": tilt, "yaw": yaw, "off": float(np.linalg.norm((np.asarray(helmet_pos, float) - seat)[:2])),
            "up": float(np.asarray(helmet_pos, float)[2] - seat[2])}


# -- the parts -----------------------------------------------------------------------------------------------------------

class _Part(Box):
    def _check(self) -> None:
        if not self.name.isidentifier():
            raise ValueError(f"object name {self.name!r} must be a Python identifier")


@dataclass(frozen=True)
class Head(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Post(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Helmet(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Link(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    before: str = ""            # what its first end is joined to: a helmet (or, for a test rig, a head), or the link before
    after: str = ""             # the buckle half, for the last link
    side: float = 1.0           # +1: the strap on the helmet's left (+y)
    at: tuple = ()              # for a test rig without a helmet: the anchor in the ``before`` body's frame


@dataclass(frozen=True)
class Half(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    kind: str = "socket"


@dataclass(frozen=True)
class Prong(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    plug: str = ""
    side: float = 1.0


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

    def look(self, color, rough=0.6, metal=0.0) -> str:
        from yam_arena.station import linear_rgb

        key = (tuple(color), rough, metal)
        if key not in self.looks:
            path = f"{self.path}/Looks/v{len(self.looks)}"
            vis = self.sim_utils.PreviewSurfaceCfg(diffuse_color=linear_rgb(color), roughness=rough, metallic=metal)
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

    def body(self, path, mass, lin_damp=0.05, ang_damp=0.1, iterations=None, fixed=False):
        from pxr import PhysxSchema, UsdPhysics

        prim = self.UsdGeom.Xform.Define(self.stage, path).GetPrim()
        rigid = UsdPhysics.RigidBodyAPI.Apply(prim)
        if fixed:
            rigid.CreateKinematicEnabledAttr(True)
        UsdPhysics.MassAPI.Apply(prim).CreateMassAttr(float(mass))
        rb = PhysxSchema.PhysxRigidBodyAPI.Apply(prim)
        rb.CreateMaxDepenetrationVelocityAttr(0.3)
        rb.CreateLinearDampingAttr(lin_damp)
        rb.CreateAngularDampingAttr(ang_damp)
        if iterations:
            rb.CreateSolverPositionIterationCountAttr(int(iterations))
            rb.CreateSolverVelocityIterationCountAttr(4)
        return prim

    def hull(self, path, points, look, mat=None, offset=0.0008, patch=0.0):
        """A convex piece: drawn as its hull's faces, and a convex-hull collider if ``mat`` is given."""
        from isaaclab.sim.utils import bind_physics_material, bind_visual_material
        from pxr import PhysxSchema, UsdPhysics, Vt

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
            UsdPhysics.CollisionAPI.Apply(prim)
            UsdPhysics.MeshCollisionAPI.Apply(prim).CreateApproximationAttr("convexHull")
            cp = PhysxSchema.PhysxCollisionAPI.Apply(prim)
            cp.CreateContactOffsetAttr(offset)
            cp.CreateRestOffsetAttr(0.0)
            if patch:                                # soft foam meets a pad over a patch, which resists twisting
                cp.CreateTorsionalPatchRadiusAttr(float(patch))
                cp.CreateMinTorsionalPatchRadiusAttr(float(patch))
            bind_physics_material(str(prim.GetPath()), mat, stage=self.stage)
        return prim

    def pieces(self, stem, pieces, mat, rough=0.6, patch=0.0):
        for n, piece in enumerate(pieces):
            pts, color = piece[0], piece[1]
            solid = len(piece) < 3 or piece[2]
            self.hull(f"{stem}_{n}", pts, self.look(color, rough=rough), mat if solid else None, patch=patch)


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


# -- spawning ----------------------------------------------------------------------------------------------------------

_SPECS: dict = {}
_PATHS: dict = {}                      # where each kit object's prim was spawned


def _pill(a, path, length, radius, mat, offset=0.0005):
    """A capsule collider along x (not drawn), ``length`` between the centres of its round ends."""
    from isaaclab.sim.utils import bind_physics_material
    from pxr import PhysxSchema, UsdGeom, UsdPhysics

    cap = UsdGeom.Capsule.Define(a.stage, path)
    cap.CreateAxisAttr("X")
    cap.CreateHeightAttr(float(length))
    cap.CreateRadiusAttr(float(radius))
    UsdGeom.Imageable(cap.GetPrim()).MakeInvisible()
    prim = cap.GetPrim()
    UsdPhysics.CollisionAPI.Apply(prim)
    cp = PhysxSchema.PhysxCollisionAPI.Apply(prim)
    cp.CreateContactOffsetAttr(offset)
    cp.CreateRestOffsetAttr(0.0)
    bind_physics_material(str(prim.GetPath()), mat, stage=a.stage)
    return prim


def _start(cfg, prim_path, translation, orientation, mass=None, iterations=None, fixed=False, friction=FRICTION, **damp):
    spec = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    prim = a.body(prim_path, float(spec.mass if mass is None else mass), iterations=iterations, fixed=fixed, **damp)
    from pxr import PhysxSchema

    PhysxSchema.PhysxRigidBodyAPI(prim).CreateSleepThresholdAttr(0.0)
    return spec, a, a.mat("part", *friction)


def _spawn_head(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a, m = _start(cfg, prim_path, translation, orientation, fixed=True, friction=SMOOTH)
    a.pieces(f"{prim_path}/p", head_pieces(), m, rough=0.9)
    return a.root


def _spawn_post(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a, m = _start(cfg, prim_path, translation, orientation, fixed=True)
    a.pieces(f"{prim_path}/p", post_pieces(), m, rough=0.8)
    return a.root


def _spawn_helmet(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a, m = _start(cfg, prim_path, translation, orientation, iterations=32, friction=SMOOTH)
    a.pieces(f"{prim_path}/p", helmet_pieces(), m, rough=0.35, patch=PAD_PATCH)
    return a.root


def _spawn_link(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a, m = _start(cfg, prim_path, translation, orientation, mass=LINK_INERTIA, iterations=32, lin_damp=2.0, ang_damp=2.0)
    a.pieces(f"{prim_path}/v", [(_slab((-PITCH / 2, -WEB_W / 2, -WEB_T / 2), (PITCH / 2, WEB_W / 2, WEB_T / 2)), WEB, False)], m, rough=0.9)
    _pill(a, f"{prim_path}/bar", PITCH - 2 * LINK_R, LINK_R, m)
    # The strap's pieces do not collide with one another (a strap folded on itself is not modelled).
    from pxr import Sdf, UsdPhysics

    parent = prim_path.rsplit("/", 1)[0]
    others = [Sdf.Path(f"{parent}/{o.name}") for o in _SPECS.values() if isinstance(o, Link) and o.name != spec.name]
    UsdPhysics.FilteredPairsAPI.Apply(a.root).CreateFilteredPairsRel().SetTargets(others)
    return a.root


def _spawn_half(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a, m = _start(cfg, prim_path, translation, orientation, mass=HALF_INERTIA, iterations=64, friction=SLICK,
                        lin_damp=1.0, ang_damp=2.0)
    a.pieces(f"{prim_path}/p", socket_pieces() if spec.kind == "socket" else plug_pieces(), m, rough=0.4, patch=PAD_PATCH)
    return a.root


def _spawn_prong(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a, m = _start(cfg, prim_path, translation, orientation, mass=PRONG_INERTIA, iterations=64, friction=SLICK)
    a.pieces(f"{prim_path}/p", prong_pieces(spec.side), m, rough=0.4)
    return a.root


_SPAWNERS = {Head: _spawn_head, Post: _spawn_post, Helmet: _spawn_helmet, Link: _spawn_link, Half: _spawn_half, Prong: _spawn_prong}
_BOUNDS: dict = {}


def _points_of(spec) -> np.ndarray:
    if isinstance(spec, Head):
        return np.vstack([p[0] for p in head_pieces()])
    if isinstance(spec, Helmet):
        return np.vstack([p[0] for p in helmet_pieces()])
    if isinstance(spec, Post):
        return np.vstack([p[0] for p in post_pieces()])
    if isinstance(spec, Half):
        return np.vstack([p[0] for p in (socket_pieces() if spec.kind == "socket" else plug_pieces())])
    if isinstance(spec, Prong):
        return np.vstack([p[0] for p in prong_pieces(spec.side)])
    return _slab((-PITCH / 2, -WEB_W / 2, -LINK_R), (PITCH / 2, WEB_W / 2, LINK_R))


# -- the joints ----------------------------------------------------------------------------------------------------------

def _joints() -> list:
    """(name, kind, first body, second body, point on the first, point on the second, the second's rotation in the
    first's frame at the start, extra) for every joint whose two bodies are in the scene."""
    out = []
    hang = _quat(hang_frame())
    same = (0.0, 0.0, 0.0, 1.0)
    for s in _SPECS.values():
        if s.name not in _PATHS:
            continue
        if isinstance(s, Link) and s.before in _PATHS:
            first = _SPECS[s.before]
            if isinstance(first, Link):
                out.append((f"{s.name}_a", "strap", s.before, s.name, (PITCH / 2, 0.0, 0.0), (-PITCH / 2, 0.0, 0.0), same, None))
            else:
                at = tuple(float(v) for v in (s.at if s.at else divider(s.side)))
                out.append((f"{s.name}_a", "strap", s.before, s.name, at, (-PITCH / 2, 0.0, 0.0), hang, None))
            if s.after in _PATHS:
                end = tuple(float(v) for v in strap_end(_SPECS[s.after].kind))
                out.append((f"{s.name}_b", "strap", s.name, s.after, (PITCH / 2, 0.0, 0.0), end, same, None))
        if isinstance(s, Prong) and s.plug in _PATHS:
            out.append((f"{s.name}_slide", "slide", s.plug, s.name, tuple(float(v) for v in prong_origin(s.side)), (0.0, 0.0, 0.0), same, s.side))
    return out


def _joint_path(j) -> str:
    return f"{_PATHS[j[3]]}/{j[0]}"


def _author(j) -> None:
    """Author one joint: disabled first, its frames set, enabled last."""
    from isaaclab.sim.utils.stage import get_current_stage
    from pxr import Gf, UsdPhysics

    name, kind, first, second, pos0, pos1, rot0, extra = j
    stage = get_current_stage()
    if kind == "slide":
        jt = UsdPhysics.PrismaticJoint.Define(stage, _joint_path(j))
        jt.CreateJointEnabledAttr().Set(False)
        jt.CreateAxisAttr().Set("Y")
        lo, hi = (-TRAVEL, 0.0) if extra > 0 else (0.0, TRAVEL)
        jt.CreateLowerLimitAttr().Set(float(lo))
        jt.CreateUpperLimitAttr().Set(float(hi))
        drive = UsdPhysics.DriveAPI.Apply(jt.GetPrim(), "linear")
        drive.CreateTypeAttr().Set("force")
        drive.CreateStiffnessAttr().Set(float(SPRING))
        drive.CreateDampingAttr().Set(1.0)
        drive.CreateTargetPositionAttr().Set(0.0)
    else:
        jt = UsdPhysics.Joint.Define(stage, _joint_path(j))
        jt.CreateJointEnabledAttr().Set(False)
        for axis in ("transX", "transY", "transZ"):
            lim = UsdPhysics.LimitAPI.Apply(jt.GetPrim(), axis)
            lim.CreateLowAttr().Set(1.0)
            lim.CreateHighAttr().Set(-1.0)            # low above high: locked
        tw = UsdPhysics.LimitAPI.Apply(jt.GetPrim(), "rotX")
        tw.CreateLowAttr().Set(-float(TWIST))
        tw.CreateHighAttr().Set(float(TWIST))
        spring = UsdPhysics.DriveAPI.Apply(jt.GetPrim(), "rotX")      # webbing untwists itself
        spring.CreateTypeAttr().Set("force")
        spring.CreateStiffnessAttr().Set(float(UNTWIST * math.pi / 180.0))
        spring.CreateDampingAttr().Set(float(UNTWIST * 0.05 * math.pi / 180.0))
        spring.CreateTargetPositionAttr().Set(0.0)
    jt.CreateBody0Rel().SetTargets([_PATHS[first]])
    jt.CreateBody1Rel().SetTargets([_PATHS[second]])
    x, y, z, w = rot0
    jt.CreateLocalPos0Attr().Set(Gf.Vec3f(*(float(v) for v in pos0)))
    jt.CreateLocalRot0Attr().Set(Gf.Quatf(float(w), float(x), float(y), float(z)))
    jt.CreateLocalPos1Attr().Set(Gf.Vec3f(*(float(v) for v in pos1)))
    jt.CreateLocalRot1Attr().Set(Gf.Quatf(1.0))
    jt.CreateExcludeFromArticulationAttr().Set(True)
    jt.CreateCollisionEnabledAttr().Set(False)
    jt.CreateJointEnabledAttr().Set(True)          # last write, after the frames


def _disarm() -> None:
    """Switch every joint off (before a reset puts the parts back)."""
    from isaaclab.sim.utils.stage import get_current_stage

    stage = get_current_stage()
    for j in _joints():
        prim = stage.GetPrimAtPath(_joint_path(j))
        if prim and prim.IsValid():
            prim.GetAttribute("physics:jointEnabled").Set(False)


def _arm(environment) -> None:
    """Join the parts as the reset left them."""
    for j in _joints():
        _author(j)
    if not _ENV.get("told"):
        _ENV["told"] = True
        print(f"[helmkit] {len(_joints())} joints", file=sys.stderr, flush=True)


def _lift(environment, name: str, lift: float) -> None:
    """Hold an upward force (N) on a body until the next call."""
    import torch

    asset = environment.unwrapped.scene[name]
    t = torch.zeros((1, 1, 3), dtype=torch.float32, device=asset.device)
    f = torch.tensor([[[0.0, 0.0, float(lift)]]], dtype=torch.float32, device=asset.device)
    asset.permanent_wrench_composer.set_forces_and_torques_index(forces=f, torques=t, is_global=True)


def _carry(environment) -> None:
    """Carry the extra mass the strap's pieces and the buckle were given, so that each weighs what the real part does."""
    for s in _SPECS.values():
        if s.name not in _PATHS:
            continue
        try:
            if isinstance(s, Link):
                _lift(environment, s.name, (LINK_INERTIA - LINK_MASS) * 9.81)
            elif isinstance(s, Half):
                extra = 2 * PRONG_INERTIA if s.kind == "plug" else 0.0
                _lift(environment, s.name, (HALF_INERTIA + extra - HALF_MASS) * 9.81)
        except Exception:                            # noqa: BLE001
            continue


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


def _pose(environment, name: str):
    pose = _np(environment.unwrapped.scene[name].data.root_link_pose_w)[0]
    return pose[:3], pose[3:7]


def _rel(environment, name: str) -> tuple:
    pos, quat = _pose(environment, name)
    return pos - _origin(environment), quat


def _local_bounds(spec) -> tuple:
    if spec.name not in _BOUNDS:
        pts = _points_of(spec)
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


# -- hooks ---------------------------------------------------------------------------------------------------------------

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
    if getattr(scene, "_helmkit_patched", False):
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
    scene._helmkit_patched = True


def _patch_embodiment(module) -> None:
    cls = module.YamArenaEmbodiment
    if getattr(cls, "_helmkit_patched", False):
        return
    stock_step, stock_reset = cls._task_step, cls.reset

    def _task_step(self, *a, **k):
        _ENV["env"] = self._env
        for fn in _STEP:
            fn(self._env)
        _carry(self._env)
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
                _carry(self._env)
                return result

            base.reset = reset_then_arm
        except Exception as err:                     # noqa: BLE001
            print(f"[helmkit] joints not re-armed around the reset: {err!r}", file=sys.stderr, flush=True)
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
    cls._helmkit_patched = True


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
