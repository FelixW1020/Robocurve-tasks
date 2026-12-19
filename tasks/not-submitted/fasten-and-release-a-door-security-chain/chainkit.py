"""Parts for the door-chain task: a cut-down door on its hinge in a frame, a chain door guard, and its chain.

What a task file can list in ``OBJECTS`` (all are Box subclasses so the loader accepts them):

``Frame``   Fixed. The two door posts and, screwed to the latch-side post, the guard's chain holder: a strip with a
            raised middle that has the hole the chain's stud is parked in, and the eye the chain hangs from. Its
            ``pos`` is the point on the table under the door's latch edge, on the plane of the door's inside face; its
            x runs into the wall (away from the robot), its y along the wall toward the hinge, its z up.
``Door``    The door: a board hinged to the frame on a vertical pin at its hinge edge, opening toward the robot. It
            carries the guard's door plate (a strip with a raised channel; a slot along the channel's face with a
            keyhole at its hinge-side end) and a bar pull. Its ``pos`` is the middle of the board; shut, its axes are
            the frame's.
``Stud``    The stud on the chain's free end: a head that passes the keyhole and runs behind the slot, a neck, a disc
            to hold it by, and an eye for the chain. Free. Its ``pos`` is the middle of the disc's inner face; its x
            runs along its axis toward the head.
``Link``    One chain link, a short round-ended bar, free; ball joints join the links end to end, the first to the
            holder's eye and the last to the stud. Its ``pos`` is its middle; its x runs along it.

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

# -- the guard (m). Sourced: the maker's brochure for the Ives 481 chain door guard gives "Door Plate: 3-3/8" Long x
#    1-7/16" Wide", "Chain Holder: 1-10/16" High x 3/4" Wide", "Chain Length: 4-3/4"". Everything else is an estimate
#    from the brochure's photograph, scaled by the plate's length.
PL, PW = 0.0857, 0.0365        # door plate: along the door, and up the door (sourced)
HOLD_H, HOLD_W = 0.0413, 0.019  # chain holder: up the post, and across it (sourced)
CHAIN_L = 0.1207               # chain, from the holder's eye to the stud's eye (sourced length)
SH = 0.0015                    # sheet thickness (an estimate)
CW, CH = 0.013, 0.0055         # the plate's raised channel: its width, and how far its face stands off the door (estimates)
SW = 0.0042                    # slot width (an estimate)
KD = 0.008                     # keyhole, across (an estimate; square in the collision model)
K_END = 0.009                  # keyhole's centre from the plate's hinge-side end (an estimate)
S_END = 0.009                  # the slot's closed end from the plate's frame-side end (an estimate)
U_SLOT = PL - K_END - S_END    # keyhole centre to the slot's closed end
HAT = 0.020                    # the holder's raised middle, up the post (an estimate); it stands CH off the post
PARK_UP = 0.002                # the park hole's centre above the holder's middle (an estimate)
PARK_SLOT = 0.005              # the park hole is a keyhole: a slot SW wide runs this far down from it (an estimate; a
#                                plain hole wider than the head would not keep the stud in)
ANCHOR_DOWN = 0.015            # the chain's eye on the holder: below the holder's middle (an estimate)
ANCHOR_OUT = 0.0045            # ... and standing this far off the post (an estimate)
HEAD_D, HEAD_T = 0.007, 0.002  # the stud's head (estimates)
NECK_D, NECK_L = 0.0035, 0.003  # its neck (estimates)
DISC_D, DISC_T = 0.009, 0.004  # the disc it is held by (estimates)
EYE = 0.0015                   # the chain joins the stud this far beyond the disc's outer face (an estimate)
PARK_DROP = KD / 2 + PARK_SLOT - NECK_D / 2    # parked, the stud's axis is this far below the hole's centre
SEAT = 0.0005                  # seated, the disc's inner face stands this far off the channel's face
LINKS = 9                      # twist links (counted on the photograph)
PITCH = CHAIN_L / LINKS
LINK_R = 0.0022                # a link as a round-ended bar of this radius (an estimate for a twist link 4.4 mm across)
STUD_MASS, LINK_MASS = 0.004, 0.0012   # kg (estimates)
STUD_INERTIA, LINK_INERTIA = 0.060, 0.012   # kg the bodies are given so that the solver holds them; a constant upward
#                                             force carries the difference, so each still weighs its real mass

# -- the door section and its frame (m): all choices, not a product ------------------------------------------------------
DW, DH, TH = 0.220, 0.200, 0.035   # door board: width, height, thickness (a real interior door is 35 mm thick)
DOOR_MASS = 0.77                   # kg: that board in pine at 500 kg/m3
DOOR_GAP = 0.003                   # under the door
EDGE_GAP = 0.003                   # between the door's latch edge and the post
POST_W, HPOST_W = 0.045, 0.030     # latch-side and hinge-side posts, along the wall
PLATE_IN = 0.008                   # the plate's frame-side end from the door's latch edge
HOLDER_IN = 0.006                  # the holder's door-side edge from the post's door-side edge
HW_UP = 0.100                      # the plate's centre line and the holder's middle, above the table
PULL_IN = 0.140                    # the bar pull's middle from the door's latch edge
PULL_OUT = 0.035                   # the bar's axis off the door's face
PULL_D, PULL_L = 0.012, 0.080      # the bar: across (square in the model) and long (upright)
HINGE_DAMP = 0.05                  # N m s/rad at the hinge (an estimate)
OPEN_MAX = 85.0                    # degrees the hinge allows

WOOD = (0.80, 0.68, 0.50)
POST = (0.93, 0.93, 0.90)
BRASS = (0.83, 0.66, 0.25)
STEEL = (0.75, 0.75, 0.78)
METAL = (0.30, 0.25)            # brass and plated steel on each other (an estimate)
RUBBER = (0.90, 0.80)           # the stud's disc and the pull against a gripper's rubber pad (an estimate)
PAD_PATCH = 0.002               # radius of the patch over which a rubber pad meets the disc's rim (an estimate)
PALM_BACK = 0.065
FINGER_THICK = 0.012

# -- derived places, in the frame's own coordinates (x into the wall, y toward the hinge, z up from the table) ------------
HINGE_Y = EDGE_GAP + DW                                  # the hinge pin, on the plane of the door's face
DOOR_C = np.array([TH / 2, EDGE_GAP + DW / 2, DOOR_GAP + DH / 2])   # the middle of the shut door's board
KEY_Y = EDGE_GAP + PLATE_IN + PL - K_END                 # the keyhole's centre
MID = np.array([0.0, -HOLDER_IN - HOLD_W / 2, HW_UP])    # the holder's middle, on the post's face
HOLE = MID + np.array([0.0, 0.0, PARK_UP])               # the park hole's centre
ANCHOR = np.array([-ANCHOR_OUT, -HOLDER_IN - HOLD_W / 2, HW_UP - ANCHOR_DOWN])   # the chain's eye on the holder
STUD_D = CH + SEAT                                       # a seated stud's origin stands this far off the face
EYE_X = -(DISC_T + EYE)                                  # the stud's eye, in the stud's frame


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
        q[i], q[j], q[k] = 0.25 * s, (m[j, i] + m[i, j]) / s, (m[i, k] + m[k, i]) / s
    return tuple(float(v) for v in q)


def _rz(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def place(pos, quat, local) -> np.ndarray:
    """A point given in a part's own frame, in the world."""
    return np.asarray(pos, float) + _rotation(quat) @ np.asarray(local, float)


def to_local(point, pos, quat) -> np.ndarray:
    return _rotation(quat).T @ (np.asarray(point, float) - np.asarray(pos, float))


def door_pose(frame_pos, angle_deg: float = 0.0) -> tuple:
    """The door's position (the middle of its board) and quaternion when it stands ``angle_deg`` open."""
    rot = _rz(-math.radians(angle_deg))
    pin = np.array([0.0, HINGE_Y, 0.0])
    return np.asarray(frame_pos, float) + pin + rot @ (DOOR_C - pin), _quat(rot)


def door_angle(door_quat) -> float:
    """Degrees the door stands open (0 shut; opening swings its latch edge toward the robot)."""
    rot = _rotation(door_quat)
    return -math.degrees(math.atan2(rot[1, 0], rot[0, 0]))


def edge_travel(angle_deg: float) -> float:
    """How far the door's latch edge has moved from where it is when shut (m, the chord)."""
    return 2.0 * DW * abs(math.sin(math.radians(angle_deg) / 2.0))


def plate_point(u: float, v: float = 0.0, w: float = 0.0) -> np.ndarray:
    """A point of the door plate in the door's own frame: ``u`` from the keyhole's centre along the slot toward its
    closed (frame-side) end, ``v`` up the door from the slot's centre line, ``w`` off the door's face."""
    return np.array([-TH / 2 - w, (KEY_Y - u) - (EDGE_GAP + DW / 2), (HW_UP + v) - (DOOR_GAP + DH / 2)])


def stud_seat(door_pos, door_quat, u: float, w: float = STUD_D) -> tuple:
    """A stud's position and quaternion when it sits in the slot ``u`` from the keyhole's centre."""
    return place(door_pos, door_quat, plate_point(u, 0.0, w)), tuple(door_quat)


def stud_in_plate(stud_pos, stud_quat, door_pos, door_quat) -> tuple:
    """Where the stud is against the door plate: (u, v, w, tilt). ``u``, ``v``, ``w`` as in ``plate_point`` for the
    stud's origin; ``tilt`` is the angle in degrees between the stud's axis and the door's normal."""
    p = to_local(stud_pos, door_pos, door_quat)
    u = (KEY_Y - (EDGE_GAP + DW / 2)) - p[1]
    v = p[2] - (HW_UP - (DOOR_GAP + DH / 2))
    w = -TH / 2 - p[0]
    axis = _rotation(door_quat).T @ _rotation(stud_quat)[:, 0]
    return float(u), float(v), float(w), math.degrees(math.acos(float(np.clip(axis[0], -1.0, 1.0))))


BEHIND = CH - SH + NECK_L + 0.0006     # a stud's origin is at most this far off the face when its head is behind the sheet


def in_track(u: float, v: float, w: float) -> bool:
    """The stud's head is behind the channel's face, in the keyhole or along the slot."""
    return bool(w <= BEHIND and -KD / 2 <= u <= U_SLOT and abs(v) <= KD / 2)


FAST_U = 0.010                         # slid at least this far from the keyhole's centre, the head cannot come out


def fastened(u: float, v: float, w: float) -> bool:
    return bool(in_track(u, v, w) and u >= FAST_U)


def stud_in_holder(stud_pos, frame_pos) -> tuple:
    """Where the stud is against the holder's park hole: (dy, dz, w), its origin from the hole's centre along the
    wall and up, and off the post's face."""
    p = np.asarray(stud_pos, float) - np.asarray(frame_pos, float) - HOLE
    return float(p[1]), float(p[2]), float(-p[0])


def parked(dy: float, dz: float, w: float) -> bool:
    """The stud's head is behind the holder's raised face, in its keyhole (the hole or the slot below it)."""
    return bool(w <= BEHIND and abs(dy) <= KD / 2 and -(KD / 2 + PARK_SLOT) <= dz <= KD / 2)


def park_pose(frame_pos) -> tuple:
    """The stud parked: its neck resting in the bottom of the keyhole's slot."""
    return np.asarray(frame_pos, float) + HOLE + np.array([-STUD_D, 0.0, -PARK_DROP + 0.0002]), (0.0, 0.0, 0.0, 1.0)


def hang(a, e, n: int = LINKS, pitch: float = PITCH, rounds: int = 4000) -> np.ndarray:
    """The n + 1 joints of a chain of n links hanging between ``a`` and ``e`` (a relaxation: gravity, then lengths)."""
    a, e = np.asarray(a, float), np.asarray(e, float)
    span = float(np.linalg.norm(e - a))
    t = np.linspace(0.0, 1.0, n + 1)[:, None]
    pts = a + t * (e - a)
    sag = math.sqrt(max(0.0, (n * pitch) ** 2 - span ** 2)) / 2
    pts[:, 2] -= sag * np.sin(np.pi * t[:, 0])
    for _ in range(rounds):
        pts[1:-1, 2] -= 2e-5
        for i in range(n):
            d = pts[i + 1] - pts[i]
            ln = float(np.linalg.norm(d))
            corr = (ln - pitch) / max(ln, 1e-9) * d
            if i == 0:
                pts[1] -= corr
            elif i == n - 1:
                pts[i] += corr
            else:
                pts[i] += corr / 2
                pts[i + 1] -= corr / 2
    for _ in range(200):                                   # lengths only, to finish
        for i in range(n):
            d = pts[i + 1] - pts[i]
            ln = float(np.linalg.norm(d))
            corr = (ln - pitch) / max(ln, 1e-9) * d
            if i == 0:
                pts[1] -= corr
            elif i == n - 1:
                pts[i] += corr
            else:
                pts[i] += corr / 2
                pts[i + 1] -= corr / 2
    return pts


def link_pose(p0, p1) -> tuple:
    """A link's position and quaternion with its ends at ``p0`` and ``p1``."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    x = (p1 - p0) / np.linalg.norm(p1 - p0)
    ref = np.array([0.0, 1.0, 0.0]) if abs(x[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    z = np.cross(x, ref)
    z /= np.linalg.norm(z)
    return (p0 + p1) / 2, _quat(np.column_stack([x, np.cross(z, x), z]))


def chain_start(frame_pos) -> list:
    """The links' start poses: the chain hanging from the holder's eye to the parked stud's eye."""
    sp, sq = park_pose(frame_pos)
    pts = hang(np.asarray(frame_pos, float) + ANCHOR, place(sp, sq, (EYE_X, 0.0, 0.0)))
    return [link_pose(pts[i], pts[i + 1]) for i in range(LINKS)]


def chain_reach(stud_pos, stud_quat, frame_pos) -> float:
    """Distance from the holder's eye to the stud's eye (m); the chain is taut when it nears CHAIN_L."""
    return float(np.linalg.norm(place(stud_pos, stud_quat, (EYE_X, 0.0, 0.0)) - np.asarray(frame_pos, float) - ANCHOR))


# -- shapes (pure): lists of (tag, centre, size[, turn about x in degrees]) in each part's own frame -------------------------
def frame_boards() -> list:
    out = [("post", (TH / 2, -POST_W / 2, DH / 2), (TH, POST_W, DH + 2 * DOOR_GAP)),
           ("hpost", (TH / 2, HINGE_Y + 0.002 + HPOST_W / 2, DH / 2), (TH, HPOST_W, DH + 2 * DOOR_GAP))]
    y, z = float(MID[1]), float(MID[2])
    end = (HOLD_H - HAT) / 2                                        # each flat end of the holder
    for tag, s in (("hold_lo", -1.0), ("hold_hi", 1.0)):
        out.append((tag, (-SH / 2, y, z + s * (HAT / 2 + end / 2)), (SH, HOLD_W, end)))
        out.append((tag + "_wall", (-CH / 2, y, z + s * (HAT / 2 - SH / 2)), (CH, HOLD_W, SH)))
    face_x = -(CH - SH / 2)
    lo, hi = z - HAT / 2 + SH, z + HAT / 2 - SH                     # the raised face, between its two walls
    zc = float(HOLE[2])
    side = (HOLD_W - KD) / 2
    for tag, s in (("hat_l", -1.0), ("hat_r", 1.0)):                # the face beside the keyhole
        out.append((tag, (face_x, y + s * (KD / 2 + side / 2), (lo + hi) / 2), (SH, side, hi - lo)))
    out.append(("hat_hi", (face_x, y, (zc + KD / 2 + hi) / 2), (SH, KD, hi - (zc + KD / 2))))    # above the hole
    cheek, foot = (KD - SW) / 2, zc - KD / 2 - PARK_SLOT            # beside the slot, and the slot's bottom
    for tag, s in (("cheek_l", -1.0), ("cheek_r", 1.0)):
        out.append((tag, (face_x, y + s * (SW / 2 + cheek / 2), (lo + zc - KD / 2) / 2), (SH, cheek, zc - KD / 2 - lo)))
    out.append(("hat_lo", (face_x, y, (lo + foot) / 2), (SH, SW, foot - lo)))
    out.append(("eye", (-(SH + ANCHOR_OUT) / 2, float(ANCHOR[1]), float(ANCHOR[2])), (ANCHOR_OUT - SH, 0.004, 0.004)))
    return out


def door_boards() -> list:
    out = [("board", (0.0, 0.0, 0.0), (TH, DW, DH))]
    y_lo = float(plate_point(U_SLOT + S_END)[1])                    # the plate's frame-side end
    y_hi = y_lo + PL
    yc, zc = (y_lo + y_hi) / 2, float(plate_point(0.0)[2])
    x0 = -TH / 2
    wing = (PW - CW) / 2
    for tag, s in (("flange_lo", -1.0), ("flange_hi", 1.0)):
        out.append((tag, (x0 - SH / 2, yc, zc + s * (CW / 2 + wing / 2)), (SH, PL, wing)))
        out.append((tag.replace("flange", "wall"), (x0 - CH / 2, yc, zc + s * (CW / 2 - SH / 2)), (CH, PL, SH)))
    fx = x0 - (CH - SH / 2)
    inner = CW - 2 * SH                                             # the face between the walls
    y_key = float(plate_point(0.0)[1])
    y_end = float(plate_point(U_SLOT)[1])                           # the slot's closed end
    out.append(("face_end", (fx, (y_lo + y_end) / 2, zc), (SH, y_end - y_lo, inner)))
    out.append(("face_key", (fx, (y_key + KD / 2 + y_hi) / 2, zc), (SH, y_hi - (y_key + KD / 2), inner)))
    slot_len, rail = (y_key - KD / 2) - y_end, (inner - SW) / 2
    key_rail = (inner - KD) / 2
    for tag, s in (("lo", -1.0), ("hi", 1.0)):
        out.append((f"rail_{tag}", (fx, y_end + slot_len / 2, zc + s * (SW / 2 + rail / 2)), (SH, slot_len, rail)))
        out.append((f"key_{tag}", (fx, y_key, zc + s * (KD / 2 + key_rail / 2)), (SH, KD, key_rail)))
    yp, zp = -DW / 2 + PULL_IN, 0.0                                 # the bar pull and its two posts
    out.append(("pull", (x0 - PULL_OUT, yp, zp), (PULL_D, PULL_D, PULL_L)))
    for tag, s in (("pull_lo", -1.0), ("pull_hi", 1.0)):
        out.append((tag, (x0 - (PULL_OUT - PULL_D / 2) / 2, yp, zp + s * (PULL_L / 2 - 0.006)), (PULL_OUT - PULL_D / 2, 0.008, 0.008)))
    return out


def _disc(tag: str, x: float, dia: float, thick: float) -> list:
    """A disc on the x axis as three boxes turned 0, 60 and 120 degrees about it (a twelve-sided prism)."""
    side = dia * math.tan(math.radians(15.0))
    return [(f"{tag}{k}", (x, 0.0, 0.0), (thick, dia, side), 60.0 * k) for k in range(3)]


def stud_boards() -> list:
    return (_disc("head", NECK_L + HEAD_T / 2, HEAD_D, HEAD_T) + _disc("disc", -DISC_T / 2, DISC_D, DISC_T)
            + [("eye", (-DISC_T - EYE / 2, 0.0, 0.0), (EYE, 0.003, 0.003), 0.0)])


# -- the parts -----------------------------------------------------------------------------------------------------------

class _Part(Box):
    def _check(self) -> None:
        if not self.name.isidentifier():
            raise ValueError(f"object name {self.name!r} must be a Python identifier")


@dataclass(frozen=True)
class Frame(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Door(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    frame: str = ""


@dataclass(frozen=True)
class Stud(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Link(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    before: str = ""            # what its first end hangs from: the frame (at the holder's eye) or the link before
    after: str = ""             # the stud, for the last link


@dataclass(frozen=True)
class KitState(ObjectState):
    """A kit object as the simulator has it; ``pos`` is its own origin (see each class)."""

    joints: dict = field(default_factory=dict)


# -- authoring helpers -----------------------------------------------------------------------------------------------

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

    def mat(self, key, sf, df, bounce=0.0) -> str:
        if key not in self.mats:
            path = f"{self.path}/Looks/phys_{key}"
            try:
                pm = self.sim_utils.RigidBodyMaterialCfg(static_friction=sf, dynamic_friction=df, restitution=bounce,
                                                         friction_combine_mode="average", restitution_combine_mode="average")
            except TypeError:
                pm = self.sim_utils.RigidBodyMaterialCfg(static_friction=sf, dynamic_friction=df, restitution=bounce)
            pm.func(path, pm)
            self.mats[key] = path
        return self.mats[key]

    def body(self, path, mass, lin_damp=0.05, ang_damp=0.1, iterations=None, depen=0.3, fixed=False):
        from pxr import PhysxSchema, UsdPhysics

        prim = self.UsdGeom.Xform.Define(self.stage, path).GetPrim()
        rigid = UsdPhysics.RigidBodyAPI.Apply(prim)
        if fixed:
            rigid.CreateKinematicEnabledAttr(True)
        UsdPhysics.MassAPI.Apply(prim).CreateMassAttr(float(mass))
        rb = PhysxSchema.PhysxRigidBodyAPI.Apply(prim)
        rb.CreateMaxDepenetrationVelocityAttr(float(depen))
        rb.CreateLinearDampingAttr(lin_damp)
        rb.CreateAngularDampingAttr(ang_damp)
        rb.CreateSleepThresholdAttr(0.0)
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

    def bar(self, path, centre, size, look, mat=None, offset=0.0008, patch=0.0, turn_x=0.0):
        """A box of ``size`` at ``centre``, turned ``turn_x`` degrees about its own x: a box collider (thin plates
        cannot be cooked as convex hulls for the GPU pipeline, and then collide with nothing)."""
        from isaaclab.sim.utils import bind_visual_material

        cube = self.UsdGeom.Cube.Define(self.stage, path)
        cube.CreateSizeAttr(1.0)
        cube.AddTranslateOp().Set(self.Gf.Vec3d(*(float(v) for v in centre)))
        if turn_x:
            h = math.radians(turn_x) / 2
            cube.AddOrientOp().Set(self.Gf.Quatf(math.cos(h), math.sin(h), 0.0, 0.0))
        cube.AddScaleOp().Set(self.Gf.Vec3f(*(float(v) for v in size)))
        prim = cube.GetPrim()
        if look:
            bind_visual_material(str(prim.GetPath()), look, stage=self.stage)
        if mat:
            self._collide(prim, mat, offset, patch)
        return prim

    def pill(self, path, centre, length, radius, look, mat=None, offset=0.0008):
        """A capsule along x, ``length`` between the centres of its round ends."""
        from isaaclab.sim.utils import bind_visual_material

        cap = self.UsdGeom.Capsule.Define(self.stage, path)
        cap.CreateAxisAttr("X")
        cap.CreateHeightAttr(float(length))
        cap.CreateRadiusAttr(float(radius))
        cap.AddTranslateOp().Set(self.Gf.Vec3d(*(float(v) for v in centre)))
        prim = cap.GetPrim()
        if look:
            bind_visual_material(str(prim.GetPath()), look, stage=self.stage)
        if mat:
            self._collide(prim, mat, offset)
        return prim


# -- spawning ----------------------------------------------------------------------------------------------------------

_SPECS: dict = {}
_PATHS: dict = {}                      # where each kit object's prim was spawned


def _start(cfg, prim_path, translation, orientation, mass=None, **kw):
    spec = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    a.body(prim_path, float(spec.mass if mass is None else mass), **kw)
    return spec, a


def _spawn_frame(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, fixed=True)
    m = a.mat("metal", *METAL)
    post, brass = a.look(POST, rough=0.7), a.look(BRASS, rough=0.35, metal=0.8)
    for tag, centre, size in frame_boards():
        # the chain's eye is drawn but does not collide: the first link's round end sits where it is
        a.bar(f"{prim_path}/{tag}", centre, size, post if "post" in tag else brass, None if tag == "eye" else m)
    return a.root


def _spawn_door(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, iterations=32, ang_damp=0.05)
    m, grip = a.mat("metal", *METAL), a.mat("grip", *RUBBER)
    wood, brass, steel = a.look(WOOD, rough=0.7), a.look(BRASS, rough=0.35, metal=0.8), a.look(STEEL, rough=0.4, metal=0.8)
    for tag, centre, size in door_boards():
        pull = tag.startswith("pull")
        a.bar(f"{prim_path}/{tag}", centre, size, wood if tag == "board" else (steel if pull else brass), grip if pull else m)
    return a.root


def _spawn_stud(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, mass=STUD_INERTIA, iterations=64, ang_damp=0.2)
    m, grip, brass = a.mat("metal", *METAL), a.mat("grip", *RUBBER), a.look(BRASS, rough=0.35, metal=0.8)
    for tag, centre, size, turn in stud_boards():
        disc = tag.startswith("disc")
        a.bar(f"{prim_path}/{tag}", centre, size, brass, grip if disc else m, offset=0.0005, patch=PAD_PATCH if disc else 0.0,
              turn_x=turn)
    a.pill(f"{prim_path}/neck", (NECK_L / 2, 0.0, 0.0), NECK_L, NECK_D / 2, brass, m, offset=0.0005)
    return a.root


def _spawn_link(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, mass=LINK_INERTIA, iterations=32, lin_damp=0.2, ang_damp=0.5)
    a.pill(f"{prim_path}/bar", (0.0, 0.0, 0.0), PITCH - 2 * LINK_R, LINK_R, a.look(BRASS, rough=0.35, metal=0.8), a.mat("metal", *METAL))
    # The links do not collide with one another: the chain hangs from two points one above the other, so its two
    # legs lie against each other, and round-ended bars (unlike real twist links) cannot rest that way.
    from pxr import Sdf, UsdPhysics

    parent = prim_path.rsplit("/", 1)[0]
    others = [Sdf.Path(f"{parent}/{o.name}") for o in _SPECS.values() if isinstance(o, Link) and o.name != spec.name]
    UsdPhysics.FilteredPairsAPI.Apply(a.root).CreateFilteredPairsRel().SetTargets(others)
    return a.root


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


_SPAWNERS = {Frame: _spawn_frame, Door: _spawn_door, Stud: _spawn_stud, Link: _spawn_link}
_BOUNDS: dict = {}


def _points_of(spec) -> np.ndarray:
    if isinstance(spec, Frame):
        return np.array([[-CH, -POST_W, 0.0], [TH, HINGE_Y + HPOST_W, DH]])
    if isinstance(spec, Door):
        return np.array([[-TH / 2 - PULL_OUT - PULL_D / 2, -DW / 2, -DH / 2], [TH / 2, DW / 2, DH / 2]])
    if isinstance(spec, Stud):
        return np.array([[-DISC_T - EYE, -DISC_D / 2, -DISC_D / 2], [NECK_L + HEAD_T, DISC_D / 2, DISC_D / 2]])
    return np.array([[-PITCH / 2, -LINK_R, -LINK_R], [PITCH / 2, LINK_R, LINK_R]])


# -- the joints ----------------------------------------------------------------------------------------------------------

def _joints() -> list:
    """(name, kind, first body, second body, point on the first, point on the second) for every joint whose two
    bodies are in the scene."""
    out = []
    for s in _SPECS.values():
        if isinstance(s, Door) and s.frame in _PATHS and s.name in _PATHS:
            pin = (0.0, HINGE_Y, float(DOOR_C[2]))
            out.append((f"{s.name}_hinge", "hinge", s.frame, s.name, pin, (-TH / 2, DW / 2, 0.0)))
        if isinstance(s, Link) and s.name in _PATHS and s.before in _PATHS:
            first = _SPECS[s.before]
            at = tuple(float(v) for v in ANCHOR) if isinstance(first, Frame) else (PITCH / 2, 0.0, 0.0)
            out.append((f"{s.name}_a", "ball", s.before, s.name, at, (-PITCH / 2, 0.0, 0.0)))
            if s.after in _PATHS:
                out.append((f"{s.name}_b", "ball", s.name, s.after, (PITCH / 2, 0.0, 0.0), (EYE_X, 0.0, 0.0)))
    return out


def _joint_path(j) -> str:
    return f"{_PATHS[j[3]]}/{j[0]}"


def _author(j) -> None:
    """Author one joint: disabled first, its frames set, enabled last."""
    from isaaclab.sim.utils.stage import get_current_stage
    from pxr import Gf, UsdPhysics

    name, kind, first, second, pos0, pos1 = j
    stage = get_current_stage()
    if kind == "hinge":
        jt = UsdPhysics.RevoluteJoint.Define(stage, _joint_path(j))
        jt.CreateJointEnabledAttr().Set(False)
        jt.CreateAxisAttr().Set("Z")
        jt.CreateLowerLimitAttr().Set(-float(OPEN_MAX))        # opening turns the door about -z
        jt.CreateUpperLimitAttr().Set(0.0)
        drive = UsdPhysics.DriveAPI.Apply(jt.GetPrim(), "angular")
        drive.CreateTypeAttr().Set("force")
        drive.CreateStiffnessAttr().Set(0.0)
        drive.CreateDampingAttr().Set(float(HINGE_DAMP * math.pi / 180.0))     # USD angular drives are per degree
        drive.CreateTargetVelocityAttr().Set(0.0)
    else:
        jt = UsdPhysics.SphericalJoint.Define(stage, _joint_path(j))
        jt.CreateJointEnabledAttr().Set(False)
        jt.CreateAxisAttr().Set("X")
    jt.CreateBody0Rel().SetTargets([_PATHS[first]])
    jt.CreateBody1Rel().SetTargets([_PATHS[second]])
    jt.CreateLocalPos0Attr().Set(Gf.Vec3f(*(float(v) for v in pos0)))
    jt.CreateLocalRot0Attr().Set(Gf.Quatf(1.0))
    jt.CreateLocalPos1Attr().Set(Gf.Vec3f(*(float(v) for v in pos1)))
    jt.CreateLocalRot1Attr().Set(Gf.Quatf(1.0))
    jt.CreateExcludeFromArticulationAttr().Set(True)
    # Jointed neighbours do not collide, except the first link and the frame: without that the first link swings
    # into the post and the chain is caught there.
    jt.CreateCollisionEnabledAttr().Set(bool(kind == "ball" and isinstance(_SPECS[first], Frame)))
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
        print(f"[chainkit] {len(_joints())} joints; paths: { {k: v for k, v in list(_PATHS.items())[:3]} }", file=sys.stderr, flush=True)


# -- run time ----------------------------------------------------------------------------------------------------------

def _t(x):
    return getattr(x, "torch", x)


def _np(x) -> np.ndarray:
    if hasattr(x, "numpy") and not hasattr(x, "detach"):
        return np.asarray(x.numpy(), dtype=np.float64)
    return _t(x).detach().cpu().numpy().astype(np.float64)


def _origin(environment) -> np.ndarray:
    return _np(environment.unwrapped.scene.env_origins[0])


def _pose(environment, name: str) -> tuple:
    pose = _np(environment.unwrapped.scene[name].data.root_link_pose_w)[0]
    return pose[:3] - _origin(environment), pose[3:7]


def _lift(environment, name: str, lift: float) -> None:
    """Hold an upward force (N) on a body until the next call."""
    import torch

    asset = environment.unwrapped.scene[name]
    t = torch.zeros((1, 1, 3), dtype=torch.float32, device=asset.device)
    f = torch.tensor([[[0.0, 0.0, float(lift)]]], dtype=torch.float32, device=asset.device)
    asset.permanent_wrench_composer.set_forces_and_torques_index(forces=f, torques=t, is_global=True)


def _carry(environment) -> None:
    """Carry the extra mass the stud and the links were given, so that each weighs what the real part does."""
    for s in _SPECS.values():
        if s.name not in _PATHS:
            continue
        try:
            if isinstance(s, Stud):
                _lift(environment, s.name, (STUD_INERTIA - STUD_MASS) * 9.81)
            elif isinstance(s, Link):
                _lift(environment, s.name, (LINK_INERTIA - LINK_MASS) * 9.81)
        except Exception:                            # noqa: BLE001
            continue


def _local_bounds(spec) -> tuple:
    key = type(spec)
    if key not in _BOUNDS:
        pts = _points_of(spec)
        _BOUNDS[key] = (pts.min(0), pts.max(0))
    return _BOUNDS[key]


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
    (world, relative to the env origin): the pad tips, the tool point and the palm, at the fingers' current opening."""
    from yam_arena.constants import PAD_TIP_PAST_TCP, TCP_OFFSET

    base = environment.unwrapped
    origin = _origin(environment)
    out = []
    for arm in ("left_robot", "right_robot"):
        robot = base.scene[arm]
        names = list(robot.body_names)
        pose = _np(robot.data.body_link_pose_w)[0][names.index("gripper")]
        rot = _rotation(pose[3:7])
        tcp = pose[:3] + rot @ np.array(TCP_OFFSET, float) - origin
        q, jn = _np(robot.data.joint_pos)[0], list(robot.joint_names)
        half = sum(abs(float(q[jn.index(j)])) for j in ("joint7", "joint8")) / 2 + FINGER_THICK
        pts = [tcp, tcp - rot[:, 2] * PALM_BACK]
        for s in (-1.0, 1.0):
            for along in (PAD_TIP_PAST_TCP, 0.0, -0.03, -PALM_BACK):
                pts.append(tcp + rot[:, 0] * s * half + rot[:, 2] * along)
        out.append(np.array(pts))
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
    if getattr(scene, "_chainkit_patched", False):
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
    scene._chainkit_patched = True


def _patch_embodiment(module) -> None:
    cls = module.YamArenaEmbodiment
    if getattr(cls, "_chainkit_patched", False):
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
            print(f"[chainkit] joints not re-armed around the reset: {err!r}", file=sys.stderr, flush=True)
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
    cls._chainkit_patched = True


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
