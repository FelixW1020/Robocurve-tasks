"""thermokit: a pocket dial thermometer with its sheath on as a handle, and a glass packed with ice, for yam_arena
task files.

    import pathlib, sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from thermokit import Glass, Thermometer, on_reset, on_step

- :class:`Thermometer` is a bimetal pocket thermometer (1.75 in dial, 5 in stem). One loose articulation of three
  bodies: the ``stem`` (its root: the stem, the hex calibration nut under the head, and the sheath, which is slid on
  as a handle with its wrench round the nut), the ``head`` (the case with the dial face), which turns on the nut
  against friction (joint ``head``), and the ``pointer``, which the task file drives (joint ``pointer``) to show what
  the stem's sensing end feels. ``pos`` is the stem's tip; its length runs along its own z and the handle along its
  own +y. ``offset`` is how far the dial is out (degrees F it reads high), drawn into the dial face.
- :class:`Glass` is a tumbler packed with crushed ice and water that does not move. The ice is solid, with a narrow
  channel down its middle for a stem (``pos`` is the middle of the glass's base on the table).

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

__all__ = ["Glass", "KitState", "Thermometer", "dial_art", "env", "finger_points", "gripper_points", "install",
           "joint_angles", "on_reset", "on_step", "scale_angle", "segment_distance", "set_friction", "set_target",
           "write_pose"]

# -- the thermometer (m), measured from the stem's tip ----------------------------------------------------------------
STEM_R, STEM_L = 0.0018, 0.127                   # 0.14 in stem, 5 in long
DIMPLE = 0.050                                   # the sensing end: from the tip up to the dimple
NUT_AF, NUT_H = 0.011, 0.006                     # the hex calibration nut, across flats and tall
HANDLE = (0.008, 0.140, 0.006)                   # the sheath, lying across as a handle: wide, long, thick
HANDLE_BACK = 0.008                              # its wrench end reaches this far past the stem
HEAD_R, HEAD_H = 0.022, 0.013                    # the 1.75 in case
NUT_Z = STEM_L                                   # the nut sits on the stem's top ...
HEAD_Z = STEM_L + NUT_H                          # ... and the case on the nut
FACE_R = 0.0205                                  # the dial face inside the case's rim
POINTER_L, POINTER_W = 0.0195, 0.0012
STEM_MASS, HEAD_MASS, POINTER_MASS = 0.022, 0.014, 0.0002    # stem, nut and sheath / case / pointer

# -- the dial: 0 to 220 F round 300 degrees, clockwise --------------------------------------------------------------------
SCALE = (0.0, 220.0)
DEG_PER_F = 300.0 / 220.0
MINOR_R, MAJOR_R = (0.0190, 0.0205), (0.0165, 0.0205)        # 2 F marks; 10 F marks reach further in
MINOR_W, MAJOR_W = 0.00028, 0.00060
NUMBER_R = 0.0128                                # the numbers (every 20 F) stand on this circle
DIGIT = (0.0030, 0.0017, 0.00045, 0.0006)        # height, width, stroke, gap

# -- joints ---------------------------------------------------------------------------------------------------------------
HEAD_DAMP = 0.15                                 # N m s/rad: the nut's drag while the case is being turned
HEAD_FRICTION = 0.02                             # N m: what it takes to start the case turning on the nut
POINTER_K, POINTER_D, POINTER_ARMATURE = 0.01, 0.0005, 2.0e-6

PALM_BACK = 0.065                                # a gripper's palm, this far back from its grasp point
FINGER_THICK = 0.012                             # a finger's outer face, this far out from its pad

SEGMENTS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc",
            "8": "abcdefg", "9": "abcdfg"}


class _Part(Box):
    def _check(self) -> None:
        if not self.name.isidentifier():
            raise ValueError(f"object name {self.name!r} must be a Python identifier")


@dataclass(frozen=True)
class Thermometer(_Part):
    """A pocket dial thermometer standing on its stem's tip at ``pos``. ``offset``: degrees F the dial reads high
    (negative: low) with the case where it starts. ``quat`` (xyzw) turns its own z (the stem) and y (the handle)."""

    offset: float = 0.0
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Glass(_Part):
    """A glass packed with ice that stays where it is. ``size``: inside diameter, inside diameter, height. ``base``:
    its thick bottom. ``ice``: the ice's top, above the table. ``floor``: where a stem's tip comes to rest in the
    channel, above the table. ``channel``: the channel's width (square)."""

    wall: float = 0.003
    base: float = 0.005
    ice: float = 0.110
    floor: float = 0.010
    channel: float = 0.0054


@dataclass(frozen=True)
class KitState(ObjectState):
    """A kit object as the simulator has it. For a :class:`Thermometer`, ``pos`` is the stem's tip and ``joints``
    maps ``head`` and ``pointer`` to their angles (rad), ``joint_vel`` to their speeds."""

    joints: dict = field(default_factory=dict)
    joint_vel: dict = field(default_factory=dict)


# -- geometry (pure) -------------------------------------------------------------------------------------------------

def _rotation(q) -> np.ndarray:
    x, y, z, w = (float(v) for v in q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def segment_distance(p, a, b) -> float:
    """The distance from point ``p`` to the straight piece from ``a`` to ``b``."""
    p, a, b = (np.asarray(v, float) for v in (p, a, b))
    ab = b - a
    t = float(np.clip((p - a) @ ab / max(float(ab @ ab), 1e-12), 0.0, 1.0))
    return float(np.linalg.norm(p - (a + t * ab)))


def scale_angle(value: float, offset: float = 0.0) -> float:
    """Where ``value`` (F) is printed on the dial of a thermometer that reads ``offset`` high: degrees clockwise
    (seen from above) from the case's own +y. With the case where it starts, the pointer at 32 F lies along +y, so
    the mark under it is 32 + offset."""
    return (value - 32.0 - offset) * DEG_PER_F


def digit_boxes(text: str, height: float, width: float, stroke: float, gap: float) -> list:
    """Seven-segment strokes for ``text``: ``(u, v, du, dv)`` boxes, u along the reading direction and v up the
    digits, the whole text centred on (0, 0)."""
    total = len(text) * width + (len(text) - 1) * gap
    out = []
    for k, ch in enumerate(text):
        u0 = -total / 2 + k * (width + gap) + width / 2
        h2 = height / 2
        seg = {"a": (u0, h2 - stroke / 2, width, stroke), "g": (u0, 0.0, width, stroke),
               "d": (u0, -h2 + stroke / 2, width, stroke),
               "f": (u0 - width / 2 + stroke / 2, h2 / 2, stroke, h2), "b": (u0 + width / 2 - stroke / 2, h2 / 2, stroke, h2),
               "e": (u0 - width / 2 + stroke / 2, -h2 / 2, stroke, h2), "c": (u0 + width / 2 - stroke / 2, -h2 / 2, stroke, h2)}
        out += [seg[s] for s in SEGMENTS[ch]]
    return out


def dial_art(offset: float) -> list:
    """Everything printed on the dial face, in the case's own frame (x, y in metres): ``(cx, cy, sx, sy, turn)``
    boxes, each ``sx`` by ``sy`` and turned ``turn`` rad counter-clockwise. Marks every 2 F, longer and bolder every
    10 F, and upright numbers every 20 F, as on the real dial."""
    out = []
    for v in range(int(SCALE[0]), int(SCALE[1]) + 1, 2):
        phi = math.radians(scale_angle(v, offset))
        (r0, r1), w = (MAJOR_R, MAJOR_W) if v % 10 == 0 else (MINOR_R, MINOR_W)
        r = (r0 + r1) / 2
        out.append((r * math.sin(phi), r * math.cos(phi), w, r1 - r0, -phi))
    top = math.radians(scale_angle(110.0, offset))                    # the dial's own "up": the middle of the scale
    up, right = np.array([math.sin(top), math.cos(top)]), np.array([math.cos(top), -math.sin(top)])
    for v in range(int(SCALE[0]), int(SCALE[1]) + 1, 20):
        phi = math.radians(scale_angle(v, offset))
        c = NUMBER_R * np.array([math.sin(phi), math.cos(phi)])
        for u, w, du, dv in digit_boxes(str(v), *DIGIT):
            p = c + u * right + w * up
            out.append((float(p[0]), float(p[1]), du, dv, -top))
    return out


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

    def look(self, color, rough=0.5, metal=0.0) -> str:
        from yam_arena.station import linear_rgb

        key = (tuple(color), rough, metal)
        if key not in self.looks:
            path = f"{self.path}/Looks/v{len(self.looks)}"
            vis = self.sim_utils.PreviewSurfaceCfg(diffuse_color=linear_rgb(color), roughness=rough, metallic=metal)
            vis.func(path, vis)
            self.looks[key] = path
        return self.looks[key]

    def glass(self, color, ior=1.5) -> str:
        """A see-through look (the real-time renderer ignores a plain surface's opacity)."""
        key = ("glass", tuple(color), ior)
        if key not in self.looks:
            path = f"{self.path}/Looks/g{len(self.looks)}"
            try:
                vis = self.sim_utils.GlassMdlCfg(glass_color=tuple(float(c) for c in color), frosting_roughness=0.0,
                                                 thin_walled=True, glass_ior=ior)
                vis.func(path, vis)
            except Exception as err:                                          # noqa: BLE001
                print(f"[thermokit] glass look unavailable ({err!r}); drawn as a plain surface", file=sys.stderr, flush=True)
                from yam_arena.station import linear_rgb

                vis = self.sim_utils.PreviewSurfaceCfg(diffuse_color=linear_rgb(color), roughness=0.05, opacity=0.3)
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

    def body(self, path, pos, mass, lin_damp=0.0, ang_damp=0.0, inertia=None, kinematic=False):
        from pxr import PhysxSchema, UsdPhysics

        xf = self.UsdGeom.Xform.Define(self.stage, path)
        if path != self.path and pos is not None:
            xf.AddTranslateOp(precision=self.UsdGeom.XformOp.PrecisionDouble).Set(self.Gf.Vec3d(*pos))
            xf.AddOrientOp(precision=self.UsdGeom.XformOp.PrecisionDouble).Set(self.Gf.Quatd(1, 0, 0, 0))
        prim = xf.GetPrim()
        rigid = UsdPhysics.RigidBodyAPI.Apply(prim)
        if kinematic:
            rigid.CreateKinematicEnabledAttr(True)
        m = UsdPhysics.MassAPI.Apply(prim)
        m.CreateMassAttr(float(mass))
        if inertia is not None:
            m.CreateDiagonalInertiaAttr(self.Gf.Vec3f(*(float(v) for v in inertia)))
            m.CreateCenterOfMassAttr(self.Gf.Vec3f(0.0, 0.0, 0.0))
        rb = PhysxSchema.PhysxRigidBodyAPI.Apply(prim)
        rb.CreateMaxDepenetrationVelocityAttr(0.3)
        rb.CreateLinearDampingAttr(lin_damp)
        rb.CreateAngularDampingAttr(ang_damp)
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

    def box(self, path, centre, size, look, mat=None, yaw=0.0, offset=0.0008):
        cube = self.UsdGeom.Cube.Define(self.stage, path)
        cube.CreateSizeAttr(1.0)
        cube.AddTranslateOp().Set(self.Gf.Vec3d(*(float(v) for v in centre)))
        if yaw:
            cube.AddOrientOp().Set(self.Gf.Quatf(math.cos(yaw / 2), 0.0, 0.0, math.sin(yaw / 2)))
        cube.AddScaleOp().Set(self.Gf.Vec3f(*(float(v) for v in size)))
        return self._finish(cube.GetPrim(), look, mat, offset)

    def cyl(self, path, r, z0, z1, look, mat=None, offset=0.0008):
        c = self.UsdGeom.Cylinder.Define(self.stage, path)
        c.CreateAxisAttr("Z")
        c.CreateRadiusAttr(float(r))
        c.CreateHeightAttr(float(z1 - z0))
        c.AddTranslateOp().Set(self.Gf.Vec3d(0.0, 0.0, float(z0 + z1) / 2))
        return self._finish(c.GetPrim(), look, mat, offset)


# -- spawning ----------------------------------------------------------------------------------------------------------

_SPECS: dict = {}
JOINTS = ("head", "pointer")
STEEL, RED_ABS, FACE_WHITE, INK, POINTER_RED = (0.78, 0.79, 0.81), (0.78, 0.10, 0.10), (0.97, 0.97, 0.95), (0.08, 0.08, 0.09), (0.85, 0.08, 0.06)


def _spawn_thermometer(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    """Three sibling bodies whose origins are: the stem's tip (``stem``, the articulation's root), and the top of the
    nut on the stem's axis (``head`` and ``pointer``). Both joints turn about the stem."""
    from pxr import Gf, PhysxSchema, Sdf, UsdPhysics

    spec: Thermometer = _SPECS[cfg.kit_name]
    a = _Author(prim_path, translation, orientation)
    steel = a.look(STEEL, rough=0.3, metal=0.9)
    red = a.look(RED_ABS, rough=0.5)
    white = a.look(FACE_WHITE, rough=0.6)
    ink = a.look(INK, rough=0.6)
    hand = a.look(POINTER_RED, rough=0.5)
    m_steel = a.mat("steel", 0.5, 0.4)
    m_abs = a.mat("abs", 0.7, 0.6)
    m_case = a.mat("case", 0.8, 0.7)                                     # the case's knurled rim

    stem = f"{prim_path}/stem"
    a.body(stem, (0.0, 0.0, 0.0), STEM_MASS, ang_damp=0.05)
    a.cyl(f"{stem}/rod", STEM_R, 0.0, STEM_L, steel, m_steel)
    a.cyl(f"{stem}/dimple", STEM_R + 0.0002, DIMPLE - 0.0008, DIMPLE + 0.0008, a.look((0.30, 0.31, 0.33), rough=0.4, metal=0.8))
    for k in range(3):                                                    # a hexagon is three crossed rectangles
        a.box(f"{stem}/nut_{k}", (0.0, 0.0, NUT_Z + NUT_H / 2), (NUT_AF, NUT_AF / math.sqrt(3.0), NUT_H), steel, m_steel,
              yaw=k * math.pi / 3)
    hx, hy, hz = HANDLE
    a.box(f"{stem}/handle", (0.0, hy / 2 - HANDLE_BACK, NUT_Z + hz / 2), (hx, hy, hz), red, m_abs)
    a.box(f"{stem}/clip", (0.0, hy * 0.62 - HANDLE_BACK, NUT_Z + hz + 0.0006), (0.004, hy * 0.55, 0.0012), steel)   # pocket clip

    head = f"{prim_path}/head"
    a.body(head, (0.0, 0.0, HEAD_Z), HEAD_MASS, ang_damp=0.02)
    a.cyl(f"{head}/case", HEAD_R, 0.0, HEAD_H, steel, m_case)
    a.cyl(f"{head}/face", FACE_R, HEAD_H, HEAD_H + 0.0002, white)
    for i, (cx, cy, sx, sy, turn) in enumerate(dial_art(float(spec.offset))):
        a.box(f"{head}/ink_{i}", (cx, cy, HEAD_H + 0.0003), (sx, sy, 0.0002), ink, yaw=turn)

    pointer = f"{prim_path}/pointer"
    a.body(pointer, (0.0, 0.0, HEAD_Z), POINTER_MASS, inertia=(2.0e-8, 2.0e-8, 4.0e-8))
    tail = 0.005
    a.box(f"{pointer}/hand", (0.0, (POINTER_L - tail) / 2, HEAD_H + 0.0007), (POINTER_W, POINTER_L + tail, 0.0003), hand)
    a.cyl(f"{pointer}/hub", 0.0016, HEAD_H + 0.0005, HEAD_H + 0.0011, ink)

    stage = a.stage
    for name, child, lo, hi in (("head", head, -170.0, 170.0), ("pointer", pointer, -175.0, 175.0)):
        j = UsdPhysics.RevoluteJoint.Define(stage, f"{child}/{name}")
        j.CreateAxisAttr("Z")
        j.CreateBody0Rel().SetTargets([Sdf.Path(stem)])
        j.CreateBody1Rel().SetTargets([Sdf.Path(child)])
        j.CreateLocalPos0Attr(Gf.Vec3f(0.0, 0.0, HEAD_Z))
        j.CreateLocalRot0Attr(Gf.Quatf(1, 0, 0, 0))
        j.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
        j.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
        j.CreateLowerLimitAttr(lo)
        j.CreateUpperLimitAttr(hi)
        drive = UsdPhysics.DriveAPI.Apply(j.GetPrim(), "angular")
        drive.CreateTypeAttr("force")
        k, d = (0.0, HEAD_DAMP) if name == "head" else (POINTER_K, POINTER_D)
        drive.CreateStiffnessAttr(float(k) * math.radians(1.0))             # per degree
        drive.CreateDampingAttr(float(d) * math.radians(1.0))
        if name == "pointer":
            PhysxSchema.PhysxJointAPI.Apply(j.GetPrim()).CreateArmatureAttr(POINTER_ARMATURE)
    UsdPhysics.ArticulationRootAPI.Apply(stage.GetPrimAtPath(stem))
    art = PhysxSchema.PhysxArticulationAPI.Apply(stage.GetPrimAtPath(stem))
    art.CreateEnabledSelfCollisionsAttr(False)
    art.CreateSolverPositionIterationCountAttr(32)
    art.CreateSolverVelocityIterationCountAttr(8)
    art.CreateSleepThresholdAttr(0.0)
    return a.root


def _spawn_glass(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    """A round glass (a ring of flat wall pieces on a thick base) with packed ice in it: four solid blocks set round a
    square channel, and a floor of ice under the channel. One body that nothing moves."""
    spec: Glass = _SPECS[cfg.kit_name]
    a = _Author(prim_path, translation, orientation)
    a.body(prim_path, None, 1.0, kinematic=True)
    clear = a.glass((0.94, 0.97, 0.98))
    ice = a.look((0.86, 0.92, 0.96), rough=0.35)
    m_glass = a.mat("glass", 0.5, 0.4)
    m_ice = a.mat("ice", 0.08, 0.05)
    r_in, h, w = float(spec.size[0]) / 2, float(spec.size[2]), float(spec.wall)
    a.cyl(f"{prim_path}/base", r_in + w, 0.0, spec.base, clear, m_glass)
    n = 24
    piece = 2 * (r_in + w) * math.tan(math.pi / n) + 0.0004
    for k in range(n):
        t = 2 * math.pi * k / n
        a.box(f"{prim_path}/wall_{k}", ((r_in + w / 2) * math.cos(t), (r_in + w / 2) * math.sin(t), h / 2), (w, piece, h),
              clear, m_glass, yaw=t)
    c, big = float(spec.channel) / 2, (r_in - 0.002) / math.sqrt(2.0)     # the blocks' outer corners stay inside the glass
    z0, z1 = float(spec.floor), float(spec.ice)
    for k, (x0, x1, y0, y1) in enumerate(((c, big, -c, big), (-big, c, c, big), (-big, -c, -big, c), (-c, big, -big, -c))):
        a.box(f"{prim_path}/ice_{k}", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), None, m_ice)
    a.box(f"{prim_path}/ice_floor", (0.0, 0.0, (spec.base + z0) / 2), (2 * big, 2 * big, z0 - spec.base), None, m_ice)
    a.cyl(f"{prim_path}/ice_look", r_in - 0.0005, spec.base, z1, ice)       # what is seen: ice and water to the brim line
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
    return Object(name=spec.name, object_type=ObjectType.RIGID, spawner_cfg=KitSpawnerCfg(kit_name=spec.name),
                  initial_pose=Pose(position_xyz=tuple(float(v) for v in spec.pos), rotation_xyzw=(0.0, 0.0, 0.0, 1.0)))


def _thermometer_object(spec: Thermometer):
    from isaaclab.actuators import ImplicitActuatorCfg
    from isaaclab.assets import ArticulationCfg
    from isaaclab.sim.spawners.spawner_cfg import SpawnerCfg
    from isaaclab.sim.utils import clone
    from isaaclab.utils import configclass
    from isaaclab_arena.assets.object import Object
    from isaaclab_arena.assets.object_type import ObjectType
    from isaaclab_arena.utils.pose import Pose

    @configclass
    class ThermometerSpawnerCfg(SpawnerCfg):
        func: object = clone(_spawn_thermometer)
        kit_name: str = ""

    class KitObject(Object):
        def _generate_articulation_cfg(self):
            actuators = {"head": ImplicitActuatorCfg(joint_names_expr=["head"], stiffness=0.0, damping=HEAD_DAMP,
                                                     friction=HEAD_FRICTION),
                         "pointer": ImplicitActuatorCfg(joint_names_expr=["pointer"], stiffness=POINTER_K,
                                                        damping=POINTER_D, armature=POINTER_ARMATURE)}
            cfg = ArticulationCfg(prim_path=self.prim_path, spawn=self.spawner_cfg, actuators=actuators)
            return self._add_initial_pose_to_cfg(cfg)

    _SPECS[spec.name] = spec
    return KitObject(name=spec.name, object_type=ObjectType.ARTICULATION,
                     spawner_cfg=ThermometerSpawnerCfg(kit_name=spec.name),
                     initial_pose=Pose(position_xyz=tuple(float(v) for v in spec.pos),
                                       rotation_xyzw=tuple(float(v) for v in spec.quat)))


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
    """Put a loose object (for a thermometer: its stem's tip) at ``pos`` (relative to the env origin), at rest."""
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


def joint_angles(environment, name: str) -> tuple:
    """A thermometer's joint angles and speeds (rad, rad/s), each a dict by joint name."""
    asset = environment.unwrapped.scene[name]
    names = list(asset.joint_names)
    q, v = _np(asset.data.joint_pos)[0], _np(asset.data.joint_vel)[0]
    return {n: float(q[names.index(n)]) for n in names}, {n: float(v[names.index(n)]) for n in names}


def set_target(environment, name: str, joint: str, angle: float) -> None:
    """Send joint ``joint``'s drive to ``angle`` (rad): how the task file moves the pointer."""
    import torch

    asset = environment.unwrapped.scene[name]
    ids = [list(asset.joint_names).index(joint)]
    target = torch.tensor([[float(angle)]], dtype=torch.float32, device=_t(asset.data.joint_pos).device)
    fn = getattr(asset, "set_joint_position_target_index", None)
    if fn is not None:
        fn(target=target, joint_ids=ids, env_ids=[0])
    else:
        asset.set_joint_position_target(target, joint_ids=ids)


_WARNED: set = set()


def set_friction(environment, name: str, joint: str, effort: float) -> bool:
    """Give joint ``joint`` a static and sliding friction of ``effort`` (N m). Returns whether the simulator took it;
    the joint's drag (its drive's damping) is there either way."""
    import torch

    try:
        asset = environment.unwrapped.scene[name]
        ids = [list(asset.joint_names).index(joint)]
        value = torch.tensor([[float(effort)]], dtype=torch.float32, device=_t(asset.data.joint_pos).device)
        fn = getattr(asset, "write_joint_friction_coefficient_to_sim_index", None)
        if fn is not None:
            try:
                fn(joint_friction_coeff=value, joint_dynamic_friction_coeff=value, joint_ids=ids, env_ids=[0])
            except TypeError:
                fn(joint_friction_coeff=value, joint_ids=ids, env_ids=[0])
        else:
            asset.write_joint_friction_coefficient_to_sim(value, joint_ids=ids)
        return True
    except Exception as err:                                                  # noqa: BLE001
        if (name, joint) not in _WARNED:
            _WARNED.add((name, joint))
            print(f"[thermokit] joint friction not set on {name}/{joint}: {err!r}", file=sys.stderr, flush=True)
        return False


def _box_bounds(pos, rot, lo, hi):
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    pts = corners @ rot.T + pos
    return pts.min(0), pts.max(0)


def _thermometer_state(environment, spec: Thermometer) -> KitState:
    asset = environment.unwrapped.scene[spec.name]
    origin = _origin(environment)
    bodies = list(asset.body_names)
    pose = _np(asset.data.body_link_pose_w)[0][bodies.index("stem")]
    pos, quat = pose[:3] - origin, pose[3:7]
    vel = np.zeros(6)
    try:
        vel = _np(asset.data.body_com_vel_w)[0][bodies.index("stem")]
    except Exception:                                                      # noqa: BLE001  (not every version reports it)
        pass
    q, qd = joint_angles(environment, spec.name)
    low, high = _box_bounds(pos, _rotation(quat), (-HEAD_R, -HEAD_R, 0.0), (HEAD_R, HANDLE[1] - HANDLE_BACK, HEAD_Z + HEAD_H))
    return KitState(pos=pos, quat_xyzw=quat, lin_vel=vel[:3], ang_vel=vel[3:6], low=low, high=high, joints=q, joint_vel=qd)


def _glass_state(environment, spec: Glass) -> KitState:
    asset = environment.unwrapped.scene[spec.name]
    pose = _np(asset.data.root_link_pose_w)[0]
    pos, quat = pose[:3] - _origin(environment), pose[3:7]
    r = float(spec.size[0]) / 2 + float(spec.wall)
    return KitState(pos=pos, quat_xyzw=quat, lin_vel=np.zeros(3), ang_vel=np.zeros(3), low=pos - [r, r, 0.0],
                    high=pos + [r, r, float(spec.size[2])])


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


def tool_frames(environment) -> list:
    """Each gripper's tool frame, left then right: ``(point, rotation)`` with the rotation's columns the closing
    axis, the y axis and the approach axis in the world."""
    from yam_arena.constants import TCP_OFFSET

    base = environment.unwrapped
    origin = _origin(environment)
    out = []
    for arm in ("left_robot", "right_robot"):
        robot = base.scene[arm]
        pose = _np(robot.data.body_link_pose_w)[0][list(robot.body_names).index("gripper")]
        rot = _rotation(pose[3:7])
        out.append((pose[:3] + rot @ np.array(TCP_OFFSET, float) - origin, rot))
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
    if getattr(scene, "_thermokit_patched", False):
        return
    stock_object, stock_states = scene.task_object, scene.object_states

    def task_object(spec):
        if isinstance(spec, Thermometer):
            return _thermometer_object(spec)
        if isinstance(spec, Glass):
            return _rigid_object(spec, _spawn_glass)
        return stock_object(spec)

    def object_states(environment, names):
        mine = {n for n in names if isinstance(_SPECS.get(n), (Thermometer, Glass))}
        plain = [n for n in names if n not in mine]
        out = stock_states(environment, plain) if plain else {}
        for n in mine:
            spec = _SPECS[n]
            out[n] = _thermometer_state(environment, spec) if isinstance(spec, Thermometer) else _glass_state(environment, spec)
        return {n: out[n] for n in names}

    scene.task_object = task_object
    scene.object_states = object_states
    scene._thermokit_patched = True


def _patch_embodiment(module) -> None:
    cls = module.YamArenaEmbodiment
    if getattr(cls, "_thermokit_patched", False):
        return
    stock_step, stock_reset = cls._task_step, cls.reset

    def _task_step(self, *a, **k):
        _ENV["env"] = self._env
        for fn in _STEP:
            fn(self._env)
        return stock_step(self, *a, **k)

    def reset(self, *a, **k):
        obs = stock_reset(self, *a, **k)
        _ENV["env"] = self._env
        for fn in _RESET:
            fn(self._env)
        if _RESET:                                   # show the scene as the reset callbacks left it
            try:
                base = self._env.unwrapped
                base.sim.step(render=False)          # one physics step (1/240 s) carries the written state to the bodies
                base.scene.update(base.physics_dt)
                for _ in range(3):
                    base.sim.render()
                obs = self._observation()
            except Exception as err:                 # noqa: BLE001
                print(f"[thermokit] first frame not refreshed: {err!r}", file=sys.stderr, flush=True)
        return obs

    cls._task_step, cls.reset = _task_step, reset
    cls._thermokit_patched = True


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
