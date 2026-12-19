"""meterkit: a blood-glucose meter with a sprung strip port, a test strip, a control-solution cap carrying a drop, and
fixed blocks, for yam_arena task files.

    import pathlib, sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from meterkit import Cap, Fixed, Meter, Strip, on_reset, on_step

- :class:`Fixed` is a fixed box with its own friction, look and orientation (the strip's foam block).
- :class:`Meter` is a loose hand-held meter lying on its back. ``pos`` is the middle of its underside; its own x runs
  along its length with the strip port in its -x end, y across it, z out of its display. One articulation: the case,
  and inside the port a small sprung contact (joint ``contact``) that a strip has to lift to pass under, as the
  connector springs of a real port do. The port is a funnel-mouthed slot built from boxes; a strip stops against its
  end wall. The display is drawn: :func:`display` shows up to three characters on it.
- :class:`Strip` is a loose test strip: a thin plate, ``pos`` its middle, its own x along its length with the contact
  bars at its +x end and the sample tip at its -x end, z out of the face that carries the contact bars.
- :class:`Cap` is a loose bottle cap standing on its open end (``pos`` the middle of its base) with a drop of control
  solution drawn on its top. The drop is not a simulated liquid: the task file works out what touches it.

``on_step`` and ``on_reset`` register callbacks ``fn(env)``.

The structure follows the kits used by tasks already in this repository (Box subclasses so the loader accepts the
parts, custom spawners, hooks installed through ``sys.meta_path``). Pure Python at import time; Isaac Sim is reached
only when the scene is built.
"""

from __future__ import annotations

import importlib.abc
import importlib.util
import math
import sys
from dataclasses import dataclass, field

import numpy as np
from yam_arena.task_file import Box, ObjectState

__all__ = ["Cap", "Fixed", "KitState", "Meter", "Strip", "display", "drop_top", "env", "finger_points", "gripper_points",
           "in_drop", "install", "on_reset", "on_step", "port_fit", "recolor", "show", "strip_ends", "turn_z",
           "write_joints", "write_pose"]

# -- the meter (m): 93 x 56 x 21 mm, 59.6 g with its batteries ---------------------------------------------------------
METER_L, METER_W, METER_T = 0.093, 0.056, 0.021
METER_MASS = 0.0596
PORT_Z = 0.0105                                  # the port's mid-height above the meter's underside
SLOT_W, SLOT_H = 0.0068, 0.0013                  # the slot a strip slides in: its width and height
MOUTH_W, MOUTH_H = 0.0110, 0.0036                # the funnel's mouth at the meter's end face
LEAD, SEAT = 0.003, 0.008                        # the funnel's depth; from its inner end to the slot's end wall
SKEW_MAX = 8.0                                   # deg: a strip no further out of line than this is in the slot. The slot's
                                                 # own play lets a seated strip lie up to 5.7 deg out of line (0.8 mm over
                                                 # the 8 mm seat), as it does while the meter is carried
PORT_DEPTH = LEAD + SEAT                         # a seated strip's contact end is this far inside the end face
ROLL_R = 0.0015                                  # the sprung contact: a roller across the slot ...
ROLL_IN = SEAT * 0.4                             # ... this far past the funnel's inner end
ROLL_DIP = 0.0003                                # at rest it stands this far below a strip's upper face
ROLL_K, ROLL_DAMP = 2500.0, 2.0                  # N/m, N s/m
ROLL_PRELOAD = 0.0003                            # the spring is already compressed this much at rest (0.75 N)
ROLL_TRAVEL = 0.0012
ROLL_MASS = 0.002

# -- a test strip (m) ------------------------------------------------------------------------------------------------
STRIP_L, STRIP_W, STRIP_T = 0.030, 0.0060, 0.0005
STRIP_MASS = 0.0003
STRIP_FRICTION = (0.5, 0.4)

# -- a control-solution cap and the drop on it (m) -------------------------------------------------------------------
CAP_R, CAP_H, CAP_MASS = 0.0075, 0.015, 0.0015
DROP_R, DROP_H = 0.00275, 0.0025                 # a 40 uL drop standing on the cap's top

PALM_BACK = 0.065                                # a gripper's palm, this far back from its grasp point
FINGER_THICK = 0.012                             # a finger's outer face, this far out from its pad

# seven-segment characters for the display: which of the segments a..g are lit
SEGMENTS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc",
            "8": "abcdefg", "9": "abcdfg", "E": "afged", "r": "eg", "-": "g", " ": ""}
DIGITS = 3


@dataclass(frozen=True)
class Fixed(Box):
    """A fixed task-file ``Box`` with its own friction, look and orientation (``quat``, xyzw)."""

    static_friction: float = 0.5
    dynamic_friction: float = 0.4
    roughness: float = 0.6
    metallic: float = 0.0
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


class _Part(Box):
    def _check(self) -> None:
        if not self.name.isidentifier():
            raise ValueError(f"object name {self.name!r} must be a Python identifier")


@dataclass(frozen=True)
class Meter(_Part):
    """A loose meter lying on its back. ``pos``: the middle of its underside. ``quat`` (xyzw) turns its own x (from
    the strip port along its length), y and z (out of the display) into the world."""

    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = METER_MASS
    friction: tuple = (0.5, 0.4)


@dataclass(frozen=True)
class Strip(_Part):
    """A loose test strip. ``pos``: its middle. ``quat`` (xyzw) turns its own x (sample tip to contact end), y and z
    (out of the contact-bar face) into the world."""

    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = STRIP_MASS


@dataclass(frozen=True)
class Cap(_Part):
    """A loose cap standing on its open end, with a drop on its top. ``pos``: the middle of its base."""

    mass: float | None = CAP_MASS
    drop: tuple = (0.80, 0.08, 0.10)
    friction: tuple = (0.6, 0.5)


@dataclass(frozen=True)
class KitState(ObjectState):
    """A kit object as the simulator has it. ``pos`` is the object's own origin (see its class); ``joints`` maps a
    meter's joints to their positions (m)."""

    joints: dict = field(default_factory=dict)


# -- geometry (pure) -------------------------------------------------------------------------------------------------

def _rotation(q) -> np.ndarray:
    x, y, z, w = (float(v) for v in q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def turn_z(angle: float) -> tuple:
    """The quaternion (xyzw) of a turn by ``angle`` about z."""
    return (0.0, 0.0, math.sin(angle / 2), math.cos(angle / 2))


def strip_ends(pos, quat) -> dict:
    """Points of a strip at this pose: the middle of its sample ``tip`` edge and of its ``contact`` end, and its
    ``mid``."""
    pos, rot = np.asarray(pos, float), _rotation(quat)
    return {"tip": pos - rot[:, 0] * STRIP_L / 2, "contact": pos + rot[:, 0] * STRIP_L / 2, "mid": pos}


def port_fit(strip_pos, strip_quat, meter_pos, meter_quat) -> dict:
    """How a strip sits in a meter's port. ``depth``: how far its contact end is inside the meter's end face (m,
    negative outside); ``side`` and ``lift``: that end's offset across the slot and above its mid-height; ``skew``:
    the angle between the strip and the meter's length (deg); ``face_up``: the contact bars face the display side;
    ``end_first``: the contact end, not the tip, leads into the port."""
    rs, rm = _rotation(strip_quat), _rotation(meter_quat)
    end = rm.T @ (strip_ends(strip_pos, strip_quat)["contact"] - np.asarray(meter_pos, float))
    along = float(rs[:, 0] @ rm[:, 0])
    return {"depth": float(end[0] + METER_L / 2), "side": float(end[1]), "lift": float(end[2] - PORT_Z),
            "skew": float(np.degrees(np.arccos(np.clip(abs(along), -1.0, 1.0)))),
            "face_up": bool(rs[:, 2] @ rm[:, 2] > 0.9), "end_first": bool(along > 0.9)}


def seated(fit: dict, slack: float = 0.001) -> bool:
    """The strip is fully home: its contact end within ``slack`` of the slot's end wall, inside the slot, the right
    end first and the right face up."""
    return bool(fit["depth"] >= PORT_DEPTH - slack and abs(fit["side"]) <= SLOT_W / 2 and abs(fit["lift"]) <= SLOT_H
                and fit["skew"] <= SKEW_MAX and fit["face_up"] and fit["end_first"])


def drop_top(cap_pos, cap_quat) -> np.ndarray:
    """The middle of the cap's top, where the drop stands."""
    return np.asarray(cap_pos, float) + _rotation(cap_quat)[:, 2] * CAP_H


def in_drop(p, cap_pos, cap_quat) -> bool:
    """Point ``p`` is inside the drop on the cap's top (a dome DROP_R wide at its foot and DROP_H tall)."""
    axis = _rotation(cap_quat)[:, 2]
    v = np.asarray(p, float) - drop_top(cap_pos, cap_quat)
    h = float(v @ axis)
    if not 0.0 <= h <= DROP_H:
        return False
    r = float(np.linalg.norm(v - h * axis))
    return bool(r <= DROP_R * math.sqrt(max(0.0, 1.0 - (h / DROP_H) ** 2)))


def digit_boxes(height: float, width: float, stroke: float) -> dict:
    """The seven strokes of one character as ``(u, v, du, dv)`` boxes: u along the reading direction, v up."""
    h2 = height / 2
    return {"a": (0.0, h2 - stroke / 2, width, stroke), "g": (0.0, 0.0, width, stroke),
            "d": (0.0, -h2 + stroke / 2, width, stroke),
            "f": (-width / 2 + stroke / 2, h2 / 2, stroke, h2), "b": (width / 2 - stroke / 2, h2 / 2, stroke, h2),
            "e": (-width / 2 + stroke / 2, -h2 / 2, stroke, h2), "c": (width / 2 - stroke / 2, -h2 / 2, stroke, h2)}


def _material(sim_utils, sf, df, combine="average"):
    try:
        return sim_utils.RigidBodyMaterialCfg(static_friction=sf, dynamic_friction=df, friction_combine_mode=combine)
    except TypeError:
        return sim_utils.RigidBodyMaterialCfg(static_friction=sf, dynamic_friction=df)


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

    def look(self, color, rough=0.5, metal=0.0, name: str | None = None) -> str:
        from yam_arena.station import linear_rgb

        key = name or (tuple(color), rough, metal)
        if key not in self.looks:
            path = f"{self.path}/Looks/{name or f'v{len(self.looks)}'}"
            vis = self.sim_utils.PreviewSurfaceCfg(diffuse_color=linear_rgb(color), roughness=rough, metallic=metal)
            vis.func(path, vis)
            self.looks[key] = path
        return self.looks[key]

    def mat(self, key, sf, df) -> str:
        if key not in self.mats:
            path = f"{self.path}/Looks/phys_{key}"
            pm = _material(self.sim_utils, sf, df)
            pm.func(path, pm)
            self.mats[key] = path
        return self.mats[key]

    def body(self, path, pos, mass, lin_damp=0.05, ang_damp=0.1, iterations=None):
        from pxr import PhysxSchema, UsdPhysics

        xf = self.UsdGeom.Xform.Define(self.stage, path)
        if path != self.path and pos is not None:
            xf.AddTranslateOp(precision=self.UsdGeom.XformOp.PrecisionDouble).Set(self.Gf.Vec3d(*pos))
            xf.AddOrientOp(precision=self.UsdGeom.XformOp.PrecisionDouble).Set(self.Gf.Quatd(1, 0, 0, 0))
        prim = xf.GetPrim()
        UsdPhysics.RigidBodyAPI.Apply(prim)
        UsdPhysics.MassAPI.Apply(prim).CreateMassAttr(float(mass))
        rb = PhysxSchema.PhysxRigidBodyAPI.Apply(prim)
        rb.CreateMaxDepenetrationVelocityAttr(0.3)
        rb.CreateLinearDampingAttr(lin_damp)
        rb.CreateAngularDampingAttr(ang_damp)
        if iterations:
            rb.CreateSolverPositionIterationCountAttr(int(iterations))
            rb.CreateSolverVelocityIterationCountAttr(4)
        return prim

    def collide(self, prim, mat, offset=0.0008):
        from isaaclab.sim.utils import bind_physics_material
        from pxr import PhysxSchema, UsdPhysics

        UsdPhysics.CollisionAPI.Apply(prim)
        cp = PhysxSchema.PhysxCollisionAPI.Apply(prim)
        cp.CreateContactOffsetAttr(offset)
        cp.CreateRestOffsetAttr(0.0)
        bind_physics_material(str(prim.GetPath()), mat, stage=self.stage)

    def paint(self, prim, look):
        from isaaclab.sim.utils import bind_visual_material

        bind_visual_material(str(prim.GetPath()), look, stage=self.stage)

    def _finish(self, prim, look, mat, offset=0.0008):
        if look:
            self.paint(prim, look)
        else:
            self.UsdGeom.Imageable(prim).MakeInvisible()
        if mat:
            self.collide(prim, mat, offset)
        return prim

    def box(self, path, centre, size, look, mat=None, turn=None, offset=0.0008):
        """A box; ``turn`` = (axis, angle) turns it about its own middle, axis "y" or "z"."""
        cube = self.UsdGeom.Cube.Define(self.stage, path)
        cube.CreateSizeAttr(1.0)
        cube.AddTranslateOp().Set(self.Gf.Vec3d(*(float(v) for v in centre)))
        if turn is not None:
            axis, angle = turn
            s, c = math.sin(angle / 2), math.cos(angle / 2)
            cube.AddOrientOp().Set(self.Gf.Quatf(c, 0.0, s, 0.0) if axis == "y" else self.Gf.Quatf(c, 0.0, 0.0, s))
        cube.AddScaleOp().Set(self.Gf.Vec3f(*(float(v) for v in size)))
        return self._finish(cube.GetPrim(), look, mat, offset)

    def cyl(self, path, r, centre, length, look, mat=None, axis="Z", offset=0.0008):
        c = self.UsdGeom.Cylinder.Define(self.stage, path)
        c.CreateAxisAttr(axis)
        c.CreateRadiusAttr(float(r))
        c.CreateHeightAttr(float(length))
        c.AddTranslateOp().Set(self.Gf.Vec3d(*(float(v) for v in centre)))
        return self._finish(c.GetPrim(), look, mat, offset)

    def dome(self, path, centre, radii, look):
        """A drawn-only ellipsoid."""
        s = self.UsdGeom.Sphere.Define(self.stage, path)
        s.CreateRadiusAttr(1.0)
        s.AddTranslateOp().Set(self.Gf.Vec3d(*(float(v) for v in centre)))
        s.AddScaleOp().Set(self.Gf.Vec3f(*(float(v) for v in radii)))
        return self._finish(s.GetPrim(), look, None)


# -- spawning ----------------------------------------------------------------------------------------------------------

_SPECS: dict = {}
_PATHS: dict = {}                      # where each kit object's prim was spawned
CASE_GREY, PORT_DARK, PANEL_OFF, PANEL_ON, LIT = ((0.90, 0.91, 0.92), (0.16, 0.17, 0.19), (0.20, 0.23, 0.22),
                                                  (0.70, 0.79, 0.72), (0.08, 0.09, 0.09))
PANEL = (0.040, 0.034)                 # the display window, along the meter and across it
PANEL_X = -0.010                       # its middle, along the meter
CHAR_H, CHAR_W, CHAR_STROKE, CHAR_PITCH = 0.014, 0.0075, 0.0016, 0.0105


def port_pieces() -> list:
    """The boxes that make the strip port in the meter's -x end, in the meter's frame: ``(name, centre, size, turn)``
    with ``turn`` None or ``(axis, angle)``. A funnel LEAD deep from MOUTH to SLOT, then the slot, SEAT deep."""
    x0, xm, x1 = -METER_L / 2, -METER_L / 2 + LEAD, -METER_L / 2 + PORT_DEPTH
    floor, roof = PORT_Z - SLOT_H / 2, PORT_Z + SLOT_H / 2
    lip_lo, lip_hi = PORT_Z - MOUTH_H / 2, PORT_Z + MOUTH_H / 2
    out = [("slot_floor", ((xm + x1) / 2, 0.0, floor / 2), (SEAT, METER_W, floor), None),
           ("slot_roof", ((xm + x1) / 2, 0.0, (roof + METER_T) / 2), (SEAT, METER_W, METER_T - roof), None)]
    for name, sy in (("slot_left", 1.0), ("slot_right", -1.0)):
        w = METER_W / 2 - SLOT_W / 2
        out.append((name, ((xm + x1) / 2, sy * (SLOT_W / 2 + w / 2), PORT_Z), (SEAT, w, SLOT_H), None))
    # the funnel: sloping plates 2 mm thick, with plain blocks filling the end face around them
    th = 0.002
    rise = (MOUTH_H - SLOT_H) / 2
    slope, length = math.atan2(rise, LEAD), math.hypot(LEAD, rise)
    for name, sz in (("funnel_floor", -1.0), ("funnel_roof", 1.0)):
        mid = PORT_Z + sz * (MOUTH_H + SLOT_H) / 4                    # the sloping face's mid-height
        n = np.array([math.sin(slope), 0.0, sz * math.cos(slope)])    # square to the sloping face, into the plate
        centre = np.array([(x0 + xm) / 2, 0.0, mid]) + n * th / 2
        out.append((name, tuple(centre), (length, METER_W, th), ("y", sz * slope)))
    out.append(("face_low", ((x0 + xm) / 2, 0.0, (lip_lo - 0.0004) / 2), (LEAD, METER_W, lip_lo - 0.0004), None))
    out.append(("face_high", ((x0 + xm) / 2, 0.0, (lip_hi + 0.0004 + METER_T) / 2), (LEAD, METER_W, METER_T - lip_hi - 0.0004), None))
    side = (MOUTH_W - SLOT_W) / 2
    yaw, length = math.atan2(side, LEAD), math.hypot(LEAD, side)
    for name, sy in (("funnel_left", 1.0), ("funnel_right", -1.0)):
        mid = sy * (MOUTH_W + SLOT_W) / 4
        n = np.array([math.sin(yaw), sy * math.cos(yaw), 0.0])
        centre = np.array([(x0 + xm) / 2, mid, PORT_Z]) + n * th / 2
        out.append((name, tuple(centre), (length, th, MOUTH_H), ("z", -sy * yaw)))
        w = METER_W / 2 - MOUTH_W / 2 - 0.0004
        out.append((f"face_{name[7:]}", ((x0 + xm) / 2, sy * (METER_W / 2 - w / 2), PORT_Z), (LEAD, w, MOUTH_H), None))
    return out


def roller_rest() -> np.ndarray:
    """The sprung contact's middle at rest, in the meter's frame."""
    floor = PORT_Z - SLOT_H / 2
    return np.array([-METER_L / 2 + LEAD + ROLL_IN, 0.0, floor + STRIP_T - ROLL_DIP + ROLL_R])


def _spawn_meter(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    """The case (the articulation's root, its origin in the middle of its underside) and the sprung contact on a
    slider across the port."""
    from pxr import Gf, PhysxSchema, Sdf, UsdPhysics

    spec: Meter = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    shell = a.look(spec.color, rough=0.45)
    dark = a.look(PORT_DARK, rough=0.6)
    m = a.mat("case", *spec.friction)
    m_port = a.mat("port", 0.35, 0.3)

    case, contact = f"{prim_path}/case", f"{prim_path}/contact"
    a.body(case, (0.0, 0.0, 0.0), float(spec.mass) - ROLL_MASS, iterations=32)
    body_x0 = -METER_L / 2 + PORT_DEPTH
    a.box(f"{case}/body", ((body_x0 + METER_L / 2) / 2, 0.0, METER_T / 2), (METER_L / 2 - body_x0, METER_W, METER_T), shell, m)
    for name, centre, size, turn in port_pieces():
        a.box(f"{case}/{name}", centre, size, dark if name.startswith(("slot", "funnel")) else shell, m_port, turn=turn,
              offset=0.0005)
    # the display window, three characters of seven strokes each (all drawn; shown and hidden by display()), a
    # ready mark, two buttons and the ejector slide
    top = METER_T + 0.0002
    a.box(f"{case}/panel", (PANEL_X, 0.0, top), (PANEL[0], PANEL[1], 0.0004), a.look(PANEL_OFF, rough=0.3, name="panel"))
    lit = a.look(LIT, rough=0.5)
    for i in range(DIGITS):
        u0 = (i - (DIGITS - 1) / 2) * CHAR_PITCH                         # along the reading direction (+y)
        for s, (du, dv, wu, wv) in digit_boxes(CHAR_H, CHAR_W, CHAR_STROKE).items():
            prim = a.box(f"{case}/seg_{i}_{s}", (PANEL_X - 0.003 - dv, u0 + du, top + 0.0003), (wv, wu, 0.0003), lit)
            a.UsdGeom.Imageable(prim).MakeInvisible()
    mark = a.box(f"{case}/ready", (PANEL_X + 0.013, 0.0, top + 0.0003), (0.005, 0.004, 0.0003), a.look((0.75, 0.10, 0.10)))
    a.UsdGeom.Imageable(mark).MakeInvisible()
    for name, y in (("button_left", 0.013), ("button_right", -0.013)):
        a.cyl(f"{case}/{name}", 0.005, (0.027, y, METER_T + 0.0006), 0.0012, a.look((0.30, 0.45, 0.70), rough=0.5))
    a.box(f"{case}/ejector", (-0.020, -METER_W / 2 - 0.0006, METER_T * 0.6), (0.012, 0.0012, 0.006), dark)

    rest = roller_rest()
    a.body(contact, tuple(float(v) for v in rest), ROLL_MASS)
    a.cyl(f"{contact}/roller", ROLL_R, (0.0, 0.0, 0.0), SLOT_W - 0.0008, a.look((0.80, 0.68, 0.30), rough=0.3, metal=0.9),
          m_port, axis="Y", offset=0.0005)
    j = UsdPhysics.PrismaticJoint.Define(a.stage, f"{contact}/contact")
    j.CreateAxisAttr("Z")
    j.CreateBody0Rel().SetTargets([Sdf.Path(case)])
    j.CreateBody1Rel().SetTargets([Sdf.Path(contact)])
    j.CreateLocalPos0Attr(Gf.Vec3f(*(float(v) for v in rest)))
    j.CreateLocalRot0Attr(Gf.Quatf(1, 0, 0, 0))
    j.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
    j.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
    j.CreateLowerLimitAttr(0.0)
    j.CreateUpperLimitAttr(float(ROLL_TRAVEL))
    drive = UsdPhysics.DriveAPI.Apply(j.GetPrim(), "linear")
    drive.CreateTypeAttr("force")
    drive.CreateStiffnessAttr(float(ROLL_K))
    drive.CreateDampingAttr(float(ROLL_DAMP))
    drive.CreateTargetPositionAttr(float(-ROLL_PRELOAD))
    UsdPhysics.ArticulationRootAPI.Apply(a.stage.GetPrimAtPath(case))
    art = PhysxSchema.PhysxArticulationAPI.Apply(a.stage.GetPrimAtPath(case))
    art.CreateEnabledSelfCollisionsAttr(False)
    art.CreateSolverPositionIterationCountAttr(32)
    art.CreateSolverVelocityIterationCountAttr(8)
    return a.root


def _spawn_strip(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    """A thin plate about its middle: sample tip at -x, contact bars on its +z face at +x."""
    spec: Strip = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    a.body(prim_path, None, float(spec.mass), iterations=32)
    m = a.mat("strip", *STRIP_FRICTION)
    a.box(f"{prim_path}/plate", (0.0, 0.0, 0.0), (STRIP_L, STRIP_W, STRIP_T), a.look(spec.color, rough=0.45), m, offset=0.0005)
    up = STRIP_T / 2 + 0.00008
    gold = a.look((0.82, 0.68, 0.28), rough=0.3, metal=0.9)
    for k, y in enumerate((-0.0019, 0.0, 0.0019)):
        a.box(f"{prim_path}/bar_{k}", (STRIP_L / 2 - 0.0035, y, up), (0.007, 0.0012, 0.00012), gold)
    a.box(f"{prim_path}/window", (-STRIP_L / 2 + 0.0030, 0.0, up), (0.0036, 0.0024, 0.00012),
          a.look((0.96, 0.90, 0.50), rough=0.6, name="window"))
    a.box(f"{prim_path}/tip_mark", (-STRIP_L / 2 + 0.0006, 0.0, up), (0.0012, STRIP_W, 0.00012), a.look((0.20, 0.42, 0.72)))
    return a.root


def _spawn_cap(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    """A cap standing on its open end (a plain cylinder with its base at the origin) and the drop drawn on its top."""
    spec: Cap = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    a.body(prim_path, None, float(spec.mass))
    a.cyl(f"{prim_path}/shell", CAP_R, (0.0, 0.0, CAP_H / 2), CAP_H, a.look(spec.color, rough=0.5), a.mat("cap", *spec.friction))
    a.dome(f"{prim_path}/drop", (0.0, 0.0, CAP_H), (DROP_R, DROP_R, DROP_H), a.look(spec.drop, rough=0.1))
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
    quat = tuple(float(v) for v in getattr(spec, "quat", (0.0, 0.0, 0.0, 1.0)))
    return Object(name=spec.name, object_type=ObjectType.RIGID, spawner_cfg=KitSpawnerCfg(kit_name=spec.name),
                  initial_pose=Pose(position_xyz=tuple(float(v) for v in spec.pos), rotation_xyzw=quat))


def _meter_object(spec: Meter):
    from isaaclab.actuators import ImplicitActuatorCfg
    from isaaclab.assets import ArticulationCfg
    from isaaclab.sim.spawners.spawner_cfg import SpawnerCfg
    from isaaclab.sim.utils import clone
    from isaaclab.utils import configclass
    from isaaclab_arena.assets.object import Object
    from isaaclab_arena.assets.object_type import ObjectType
    from isaaclab_arena.utils.pose import Pose

    @configclass
    class MeterSpawnerCfg(SpawnerCfg):
        func: object = clone(_spawn_meter)
        kit_name: str = ""

    class KitObject(Object):
        def _generate_articulation_cfg(self):
            actuators = {"contact": ImplicitActuatorCfg(joint_names_expr=["contact"], stiffness=ROLL_K, damping=ROLL_DAMP)}
            cfg = ArticulationCfg(prim_path=self.prim_path, spawn=self.spawner_cfg, actuators=actuators)
            return self._add_initial_pose_to_cfg(cfg)

    _SPECS[spec.name] = spec
    return KitObject(name=spec.name, object_type=ObjectType.ARTICULATION, spawner_cfg=MeterSpawnerCfg(kit_name=spec.name),
                     initial_pose=Pose(position_xyz=tuple(float(v) for v in spec.pos),
                                       rotation_xyzw=tuple(float(v) for v in spec.quat)))


def _fixed_object(scene, spec: Fixed):
    sim_utils = scene.sim_utils
    look = sim_utils.PreviewSurfaceCfg(diffuse_color=scene.linear_rgb(spec.color), roughness=spec.roughness,
                                       metallic=spec.metallic)
    cfg = sim_utils.CuboidCfg(size=tuple(spec.size),
                              physics_material=_material(sim_utils, spec.static_friction, spec.dynamic_friction),
                              visual_material=look, collision_props=scene.PhysxCollisionPropertiesCfg())
    return scene.Object(name=spec.name, object_type=scene.ObjectType.BASE, spawner_cfg=cfg,
                        initial_pose=scene.Pose(position_xyz=tuple(float(v) for v in spec.pos),
                                                rotation_xyzw=tuple(float(v) for v in spec.quat)))


_LOOSE = {Strip: _spawn_strip, Cap: _spawn_cap}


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


def write_joints(environment, name: str, positions: dict, target: float | None = None) -> None:
    """Set the joints of meter ``name`` to ``positions`` (m; the others to 0), at rest, and their drive target."""
    import torch

    asset = environment.unwrapped.scene[name]
    names = list(asset.joint_names)
    ids = list(range(len(names)))
    dev = _t(asset.data.joint_pos).device
    pos = torch.tensor([[float(positions.get(n, 0.0)) for n in names]], dtype=torch.float32, device=dev)
    fn = getattr(asset, "write_joint_state_to_sim_index", None)
    if fn is not None:
        fn(position=pos, velocity=torch.zeros_like(pos), joint_ids=ids, env_ids=[0])
    else:
        asset.write_joint_state_to_sim(pos, torch.zeros_like(pos))
    if target is not None:
        tgt = torch.full_like(pos, float(target))
        tfn = getattr(asset, "set_joint_position_target_index", None)
        if tfn is not None:
            tfn(target=tgt, joint_ids=ids, env_ids=[0])
        else:
            asset.set_joint_position_target(tgt, joint_ids=ids)


def hold_contact(environment, name: str) -> None:
    """Keep the port contact's spring pulling toward its preloaded rest (called every step)."""
    import torch

    asset = environment.unwrapped.scene[name]
    dev = _t(asset.data.joint_pos).device
    tgt = torch.full((1, len(asset.joint_names)), float(-ROLL_PRELOAD), dtype=torch.float32, device=dev)
    fn = getattr(asset, "set_joint_position_target_index", None)
    if fn is not None:
        fn(target=tgt, joint_ids=list(range(len(asset.joint_names))), env_ids=[0])
    else:
        asset.set_joint_position_target(tgt)


def _prim(name: str, part: str):
    from isaaclab.sim.utils.stage import get_current_stage

    return get_current_stage().GetPrimAtPath(f"{_PATHS[name]}/{part}")


_SHOWN: dict = {}
_SHADERS: dict = {}
_WARNED: set = set()


def _cosmetic(key, fn) -> None:
    """Run a drawing change; a failure is reported once and never stops a trial."""
    try:
        fn()
    except Exception as err:                                                  # noqa: BLE001
        if key not in _WARNED:
            _WARNED.add(key)
            print(f"[meterkit] could not draw {key}: {err!r}", file=sys.stderr, flush=True)


def show(name: str, part: str, visible: bool) -> None:
    """Show or hide a drawn part of kit object ``name`` (``part`` is its path under the object, e.g. ``"drop"``)."""
    if _ENV["env"] is None or name not in _PATHS or _SHOWN.get((name, part)) == visible:
        return
    _SHOWN[(name, part)] = visible

    def go():
        from pxr import UsdGeom

        img = UsdGeom.Imageable(_prim(name, part))
        img.MakeVisible() if visible else img.MakeInvisible()

    _cosmetic((name, part), go)


def recolor(name: str, look: str, srgb) -> None:
    """Change the colour of kit object ``name``'s look ``look`` while the simulation runs."""
    if _ENV["env"] is None or name not in _PATHS:
        return
    key = (name, look)

    def go():
        from pxr import Gf, Usd, UsdShade
        from yam_arena.station import linear_rgb

        if key not in _SHADERS:
            root = _prim(name, f"Looks/{look}")
            _SHADERS[key] = [UsdShade.Shader(p) for p in Usd.PrimRange(root) if p.IsA(UsdShade.Shader)] if root else []
        colour = Gf.Vec3f(*(float(c) for c in linear_rgb(srgb)))
        for shader in _SHADERS[key]:
            for port_name in ("diffuseColor", "diffuse_color_constant"):
                port = shader.GetInput(port_name)
                if port:
                    port.Set(colour)

    _cosmetic(key, go)


def display(name: str, text: str, ready: bool = False) -> None:
    """Show ``text`` on meter ``name``'s display: up to three of the characters in SEGMENTS, right-aligned; ``""``
    with ``ready`` False is a dark display. ``ready`` lights the apply-sample mark."""
    text = text[-DIGITS:].rjust(DIGITS)
    on = bool(text.strip()) or ready
    recolor(name, "panel", PANEL_ON if on else PANEL_OFF) if _SHOWN.get((name, "panel_on")) != on else None
    _SHOWN[(name, "panel_on")] = on
    for i, ch in enumerate(text):
        lit = SEGMENTS.get(ch, "")
        for s in "abcdefg":
            show(name, f"case/seg_{i}_{s}", s in lit)
    show(name, "case/ready", ready)


def _box_bounds(pos, rot, lo, hi):
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    pts = corners @ rot.T + pos
    return pts.min(0), pts.max(0)


def _local_box(spec) -> tuple:
    if isinstance(spec, Meter):
        return (-METER_L / 2, -METER_W / 2, 0.0), (METER_L / 2, METER_W / 2, METER_T)
    if isinstance(spec, Strip):
        return (-STRIP_L / 2, -STRIP_W / 2, -STRIP_T / 2), (STRIP_L / 2, STRIP_W / 2, STRIP_T / 2)
    return (-CAP_R, -CAP_R, 0.0), (CAP_R, CAP_R, CAP_H + DROP_H)


def _kit_state(environment, spec) -> KitState:
    asset = environment.unwrapped.scene[spec.name]
    pose = _np(asset.data.root_link_pose_w)[0]
    pos, quat = pose[:3] - _origin(environment), pose[3:7]
    vel = _np(asset.data.root_vel_w)[0] if hasattr(asset.data, "root_vel_w") else np.zeros(6)
    low, high = _box_bounds(pos, _rotation(quat), *_local_box(spec))
    joints = {}
    if isinstance(spec, Meter):
        q = _np(asset.data.joint_pos)[0]
        joints = {n: float(q[i]) for i, n in enumerate(asset.joint_names)}
    return KitState(pos=pos, quat_xyzw=quat, lin_vel=vel[:3], ang_vel=vel[3:6], low=low, high=high, joints=joints)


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
        # joint7 carries the finger on the gripper's -x side, joint8 the one on its +x side; each pad is |q| from the middle
        for side, joint in ((-1.0, "joint7"), (1.0, "joint8")):
            half = abs(float(q[names.index(joint)]))
            for depth in (PAD_TIP_PAST_TCP, 0.0, -PALM_BACK / 2, -PALM_BACK):
                for face in (0.0, FINGER_THICK):
                    pts.append(tcp + side * (half + face) * rot[:, 0] + depth * rot[:, 2])
        out.append(pts)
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
    if getattr(scene, "_meterkit_patched", False):
        return
    stock_object, stock_states = scene.task_object, scene.object_states

    def task_object(spec):
        if isinstance(spec, Meter):
            return _meter_object(spec)
        for kind, spawn in _LOOSE.items():
            if isinstance(spec, kind):
                return _rigid_object(spec, spawn)
        if isinstance(spec, Fixed):
            return _fixed_object(scene, spec)
        return stock_object(spec)

    def object_states(environment, names):
        mine = {n for n in names if isinstance(_SPECS.get(n), (Meter, Strip, Cap))}
        plain = [n for n in names if n not in mine]
        out = stock_states(environment, plain) if plain else {}
        for n in mine:
            out[n] = _kit_state(environment, _SPECS[n])
        return {n: out[n] for n in names}

    scene.task_object = task_object
    scene.object_states = object_states
    scene._meterkit_patched = True


SETTLE_STEPS = 10                               # after a reset a meter's joint is set and its pose written again


def _mechanism(environment) -> None:
    for name, spec in _SPECS.items():
        if not isinstance(spec, Meter):
            continue
        left = _SETTLE.get(name, 0)
        if left > 0:                                 # just reset: writing a joint shifts an articulation's root
            _SETTLE[name] = left - 1
            write_joints(environment, name, {}, target=-ROLL_PRELOAD)
            write_pose(environment, name, spec.pos, spec.quat)
        else:
            hold_contact(environment, name)


_SETTLE: dict = {}


def _mechanism_reset(environment) -> None:
    _SHOWN.clear()
    for name, spec in _SPECS.items():
        if isinstance(spec, Meter):
            write_joints(environment, name, {}, target=-ROLL_PRELOAD)
            write_pose(environment, name, spec.pos, spec.quat)
            _SETTLE[name] = SETTLE_STEPS


def _patch_embodiment(module) -> None:
    cls = module.YamArenaEmbodiment
    if getattr(cls, "_meterkit_patched", False):
        return
    stock_step, stock_reset = cls._task_step, cls.reset

    def _task_step(self, *a, **k):
        _ENV["env"] = self._env
        _mechanism(self._env)
        for fn in _STEP:
            fn(self._env)
        return stock_step(self, *a, **k)

    def reset(self, *a, **k):
        obs = stock_reset(self, *a, **k)
        _ENV["env"] = self._env
        _mechanism_reset(self._env)
        for fn in _RESET:
            fn(self._env)
        try:                                         # show the scene as the reset callbacks left it
            base = self._env.unwrapped
            base.sim.step(render=False)              # one physics step (1/240 s) carries the written state to the bodies
            base.scene.update(base.physics_dt)
            for _ in range(3):
                base.sim.render()
            obs = self._observation()
        except Exception as err:                     # noqa: BLE001
            print(f"[meterkit] first frame not refreshed: {err!r}", file=sys.stderr, flush=True)
        return obs

    cls._task_step, cls.reset = _task_step, reset
    cls._meterkit_patched = True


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
