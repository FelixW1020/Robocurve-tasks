"""tiekit: a nylon cable tie, a round tube and a loose cable, for yam_arena task files.

    import pathlib, sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from tiekit import Rod, Tie, Tube, on_reset, on_step

- :class:`Tie` is a cable tie: a head with a slot through it and a flexible strap, one articulation. In the tie's own
  frame (the head's middle) the strap runs along +x, its width is along y, and z is the strap's smooth face; the
  ridged face is -z. The strap is a chain of short rigid links on hinges that bend about the strap's width only, each
  with a spring back to straight that gives the strap its bending stiffness. The head's slot runs through it along z:
  the tail goes in at the ridged side (-z) and comes out at the smooth side (+z).
- The pawl is a rule, not geometry (see :func:`lock`): once the tail has been pushed far enough through the head from
  the ridged side, it can go on through but cannot come back.
- :class:`Tube` is a round tube that does not move. :class:`Rod` is a loose round rod (a length of cable).

``on_step`` and ``on_reset`` register callbacks ``fn(env)``.

The structure follows the kits used by tasks already in this repository (Box subclasses so the loader accepts the
parts, custom spawners, a chain of rigid segments with bending springs for a flexible part, hooks installed through
``sys.meta_path``). Pure Python at import time; Isaac Sim is reached only when the scene is built.
"""

from __future__ import annotations

import importlib.abc
import importlib.util
import math
import sys
from dataclasses import dataclass, field

import numpy as np
from yam_arena.task_file import Box, ObjectState

__all__ = ["KitState", "Rod", "Tie", "TieState", "Tube", "env", "finger_points", "gripper_points", "install", "lock",
           "on_reset", "on_step", "place", "segment_distance", "to_local", "unlock"]

# -- a 200 x 3.6 mm nylon 6/6 cable tie (m) ------------------------------------------------------------------------------
STRAP_W, STRAP_T = 0.0036, 0.0012        # the strap: wide, thick
HEAD = (0.0065, 0.0060, 0.0044)          # the head: along the strap, across it, tall (through the slot)
SLOT = (0.0018, 0.0041)                  # the slot through the head: along the strap (the tail's thickness), across it
STRAP_L = 0.1935                         # the strap, from the head's face to its tip: 200 mm overall
LINKS = 19                               # ... as this many rigid links
TAPER_L = 0.012                          # the tip narrows over this length
TAPER = (0.55, 0.65)                     # ... to this fraction of the strap's width and thickness
TIE_MASS = 0.0010
HEAD_SHARE = 0.15                        # the head's share of the tie's mass
# The solver cannot hold a 0.05 g link between a finger and the tube: the parts carry more inertia than they weigh.
# Their weight stays the real one: the extra is cancelled by a constant upward force on each part (see _float).
SIM_HEAD_MASS = 0.0030
SIM_LINK_MASS = 0.0005
GRAVITY = 9.81
# Bending stiffness: nylon 6/6 as ties are used, conditioned to room humidity: about 1.4 GPa (it runs from 1.2
# conditioned to 2.8 dry as moulded), times the strap's section (3.6 x 1.2 mm: 5.2e-13 m^4). Calculated, not measured.
BEND_EI = 1.4e9 * STRAP_W * STRAP_T ** 3 / 12        # N m^2
PAD_PATCH = 0.002                        # m: a finger pad bears on the head's whole side face (6.5 x 4.4 mm), which
                                         # resists turning like a patch of this radius; rigid shapes alone touch at points
GRIP_FRICTION = (1.0, 0.9)               # rubber pad on the head's sides
BEND_DAMP = 0.004                        # N m s/rad per hinge
ARMATURE = 2.0e-5                        # kg m^2 per hinge: keeps the light links' stiff springs stable at 240 Hz
BEND_MAX = math.radians(75.0)            # per hinge
TEETH_FROM_TIP = 0.015                   # the strap's first teeth are this far from its tip: the pawl holds from there
BACKLASH = 0.001                         # one tooth: the tail can come back this far before the pawl holds
FRICTION = (0.35, 0.30)                  # nylon


@dataclass(frozen=True)
class Tie(Box):
    """A cable tie. ``pos`` is the middle of its head, ``quat`` (xyzw) its orientation; it starts straight."""

    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = TIE_MASS
    meta: dict = field(default_factory=dict, compare=False, hash=False)

    @property
    def free(self) -> bool:                  # never jittered by yam_arena (its reset writes rigid poses only)
        return False


@dataclass(frozen=True)
class Tube(Box):
    """A round tube that does not move. ``pos`` is its middle, its length runs along its own x; ``size`` is
    (length, diameter, diameter)."""

    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    friction: tuple = (0.4, 0.35)
    roughness: float = 0.35
    metallic: float = 0.8


@dataclass(frozen=True)
class Rod(Box):
    """A loose round rod (a length of cable). ``pos`` is its middle, its length runs along its own x; ``size`` is
    (length, diameter, diameter)."""

    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    friction: tuple = (0.7, 0.6)


@dataclass(frozen=True)
class KitState(ObjectState):
    """A kit object as the simulator has it."""


@dataclass(frozen=True)
class TieState(ObjectState):
    """A tie as the simulator has it. ``pos``/``quat_xyzw``: its head. ``points``, ``quats``: the middle and the
    orientation of each strap link, from the head to the tip. ``bends``: each hinge's angle (rad), from the head's to the
    tip's. ``lock``: how much tail the pawl holds (m, 0 if none)."""

    points: np.ndarray = None
    quats: np.ndarray = None
    bends: np.ndarray = None
    lock: float = 0.0


SEG = STRAP_L / LINKS                    # one link's length
STRAP_Z = -HEAD[2] / 2 + STRAP_T / 2     # the strap's middle plane in the tie's frame: flush with the head's ridged side


def link_x(i: int) -> float:
    """Where link ``i``'s middle is along a straight tie, from the head's middle."""
    return HEAD[0] / 2 + (i + 0.5) * SEG


def _rotation(q) -> np.ndarray:
    x, y, z, w = (float(v) for v in q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def _quat(rot) -> tuple:
    """The quaternion (xyzw) of a rotation matrix."""
    m = np.asarray(rot, float)
    t = float(np.trace(m))
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        return ((m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4)
    i = int(np.argmax(np.diag(m)))
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(1.0 + m[i, i] - m[j, j] - m[k, k]) * 2
    q = [0.0, 0.0, 0.0, 0.0]
    q[i], q[j], q[k], q[3] = s / 4, (m[j, i] + m[i, j]) / s, (m[k, i] + m[i, k]) / s, (m[k, j] - m[j, k]) / s
    return tuple(q)


def place(pos, quat, local) -> np.ndarray:
    """A point given in a part's own frame, in the world."""
    return np.asarray(pos, float) + _rotation(quat) @ np.asarray(local, float)


def to_local(point, pos, quat) -> np.ndarray:
    """A world point in a part's own frame."""
    return _rotation(quat).T @ (np.asarray(point, float) - np.asarray(pos, float))


def segment_distance(p, a, b) -> float:
    """How far point ``p`` is from the segment a-b."""
    p, a, b = (np.asarray(v, float) for v in (p, a, b))
    ab = b - a
    t = float(np.clip((p - a) @ ab / max(float(ab @ ab), 1e-12), 0.0, 1.0))
    return float(np.linalg.norm(p - (a + t * ab)))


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

    def mat(self, key, sf, df, combine="average") -> str:
        if key not in self.mats:
            path = f"{self.path}/Looks/phys_{key}"
            pm = _material(self.sim_utils, sf, df, combine)
            pm.func(path, pm)
            self.mats[key] = path
        return self.mats[key]

    def body(self, path, mass, at=None, lin_damp=0.05, ang_damp=0.1, kinematic=False):
        from pxr import PhysxSchema, UsdPhysics

        xf = self.UsdGeom.Xform.Define(self.stage, path)
        if at is not None:
            xf.AddTranslateOp(precision=self.UsdGeom.XformOp.PrecisionDouble).Set(self.Gf.Vec3d(*(float(v) for v in at)))
            xf.AddOrientOp(precision=self.UsdGeom.XformOp.PrecisionDouble).Set(self.Gf.Quatd(1, 0, 0, 0))
        prim = xf.GetPrim()
        api = UsdPhysics.RigidBodyAPI.Apply(prim)
        if kinematic:
            api.CreateKinematicEnabledAttr(True)
        UsdPhysics.MassAPI.Apply(prim).CreateMassAttr(float(mass))
        rb = PhysxSchema.PhysxRigidBodyAPI.Apply(prim)
        rb.CreateMaxDepenetrationVelocityAttr(0.3)
        rb.CreateLinearDampingAttr(lin_damp)
        rb.CreateAngularDampingAttr(ang_damp)
        rb.CreateSolverPositionIterationCountAttr(32)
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

    def box(self, path, centre, size, look, mat=None, offset=0.0008):
        cube = self.UsdGeom.Cube.Define(self.stage, path)
        cube.CreateSizeAttr(1.0)
        cube.AddTranslateOp().Set(self.Gf.Vec3d(*(float(v) for v in centre)))
        cube.AddScaleOp().Set(self.Gf.Vec3f(*(float(v) for v in size)))
        return self._finish(cube.GetPrim(), look, mat, offset)

    def cyl_x(self, path, r, length, look, mat=None, offset=0.0008, capsule=False):
        """A cylinder (or a capsule) along x, centred on the part's origin."""
        shape = (self.UsdGeom.Capsule if capsule else self.UsdGeom.Cylinder).Define(self.stage, path)
        shape.CreateAxisAttr("X")
        shape.CreateRadiusAttr(float(r))
        shape.CreateHeightAttr(float(length))
        return self._finish(shape.GetPrim(), look, mat, offset)


# -- spawning ----------------------------------------------------------------------------------------------------------

_SPECS: dict = {}
_PATHS: dict = {}                      # where each kit object's prim was spawned
_LOCK: dict = {}                       # tie name -> how much tail its pawl holds (m)

NYLON, ALUMINIUM, BLACK = (0.90, 0.90, 0.86), (0.72, 0.73, 0.75), (0.08, 0.08, 0.09)
TIE_OFFSET = 0.0003                    # contact offset of the tie's parts: under the slot's clearance


def _spawn_tie(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    """The tie: the head (the articulation's root, at the tie's origin) and LINKS strap links on hinges about y."""
    from pxr import Gf, PhysxSchema, Sdf, UsdPhysics

    spec: Tie = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    look = a.look(spec.color if spec.color != Box("x", (0, 0, 0), (1, 1, 1)).color else NYLON, rough=0.45)
    ridged = a.look((0.70, 0.70, 0.66), rough=0.8)
    m = a.mat("nylon", *FRICTION)
    hl, hw, hh = HEAD
    st, sw = SLOT
    head = f"{prim_path}/head"
    a.body(head, SIM_HEAD_MASS, at=(0.0, 0.0, 0.0))
    wall_y = (hw - sw) / 2
    for side in (-1, 1):                                                   # the slot's two side walls
        a.box(f"{head}/side_{side + 1}", (0.0, side * (sw / 2 + wall_y / 2), 0.0), (hl, wall_y, hh), look, m, TIE_OFFSET)
    wall_x = (hl - st) / 2
    for side in (-1, 1):                                                   # ... and its front and back
        a.box(f"{head}/end_{side + 1}", (side * (st / 2 + wall_x / 2), 0.0, 0.0), (wall_x, sw, hh), look, m, TIE_OFFSET)
    # What the fingers hold: the head as one solid block. The strap's own links pass through it (they meet the slot's
    # four walls instead), so the slot stays open to the tail while a pinch on the head's sides bears on a solid.
    grip = a.box(f"{head}/grip", (0.0, 0.0, 0.0), (hl, hw + 0.0002, hh), None, a.mat("grip", *GRIP_FRICTION), TIE_OFFSET)
    patch = PhysxSchema.PhysxCollisionAPI(grip)
    patch.CreateTorsionalPatchRadiusAttr(PAD_PATCH)
    patch.CreateMinTorsionalPatchRadiusAttr(PAD_PATCH)
    paths = []
    for i in range(LINKS):
        path = f"{prim_path}/seg_{i}"
        a.body(path, SIM_LINK_MASS, at=(link_x(i), 0.0, STRAP_Z), lin_damp=0.2, ang_damp=0.5)
        if i < LINKS - 1:
            a.box(f"{path}/strap", (0.0, 0.0, 0.0), (SEG, STRAP_W, STRAP_T), look, m, TIE_OFFSET)
        else:                                                               # the tip: full section, then narrowed
            full = SEG - TAPER_L if SEG > TAPER_L else SEG * 0.25
            a.box(f"{path}/strap", (-SEG / 2 + full / 2, 0.0, 0.0), (full, STRAP_W, STRAP_T), look, m, TIE_OFFSET)
            a.box(f"{path}/tip", (SEG / 2 - (SEG - full) / 2, 0.0, 0.0),
                  (SEG - full, STRAP_W * TAPER[0], STRAP_T * TAPER[1]), look, m, TIE_OFFSET)
        a.box(f"{path}/teeth", (0.0, 0.0, -STRAP_T / 2 - 0.00003), (SEG * 0.96, STRAP_W * 0.7, 0.00005), ridged)   # drawn only
        paths.append(path)

    stage = a.stage
    rel = UsdPhysics.FilteredPairsAPI.Apply(grip).CreateFilteredPairsRel()
    for path in paths:
        rel.AddTarget(Sdf.Path(path))
    stiffness = BEND_EI / SEG                                               # N m/rad per hinge
    for i, path in enumerate(paths):
        parent = head if i == 0 else paths[i - 1]
        j = UsdPhysics.RevoluteJoint.Define(stage, f"{path}/bend_{i}")
        j.CreateAxisAttr("Y")
        j.CreateBody0Rel().SetTargets([Sdf.Path(parent)])
        j.CreateBody1Rel().SetTargets([Sdf.Path(path)])
        j.CreateLocalPos0Attr(Gf.Vec3f(float(HEAD[0] / 2), 0.0, float(STRAP_Z)) if i == 0 else Gf.Vec3f(float(SEG / 2), 0.0, 0.0))
        j.CreateLocalRot0Attr(Gf.Quatf(1, 0, 0, 0))
        j.CreateLocalPos1Attr(Gf.Vec3f(float(-SEG / 2), 0.0, 0.0))
        j.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
        j.CreateLowerLimitAttr(float(-math.degrees(BEND_MAX)))
        j.CreateUpperLimitAttr(float(math.degrees(BEND_MAX)))
        drive = UsdPhysics.DriveAPI.Apply(j.GetPrim(), "angular")
        drive.CreateTypeAttr("force")
        drive.CreateStiffnessAttr(float(stiffness * math.pi / 180))        # USD angular gains are per degree
        drive.CreateDampingAttr(float(BEND_DAMP * math.pi / 180))
        drive.CreateTargetPositionAttr(0.0)
    root = stage.GetPrimAtPath(head)
    UsdPhysics.ArticulationRootAPI.Apply(root)
    art = PhysxSchema.PhysxArticulationAPI.Apply(root)
    art.CreateEnabledSelfCollisionsAttr(True)                               # the tail meets the head's slot
    art.CreateSolverPositionIterationCountAttr(48)
    art.CreateSolverVelocityIterationCountAttr(4)
    art.CreateSleepThresholdAttr(0.0)
    return a.root


def _spawn_tube(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    """A fixed tube: a collider with no body of its own."""
    spec: Tube = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    a.cyl_x(f"{prim_path}/tube", float(spec.size[1]) / 2, float(spec.size[0]), a.look(spec.color, spec.roughness, spec.metallic),
            a.mat("tube", *spec.friction))
    return a.root


def _spawn_rod(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec: Rod = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    a.body(prim_path, float(spec.mass), lin_damp=0.1, ang_damp=0.3)
    a.cyl_x(f"{prim_path}/rod", float(spec.size[1]) / 2, float(spec.size[0]), a.look(spec.color, rough=0.7), a.mat("rod", *spec.friction))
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
    return Object(name=spec.name, object_type=ObjectType.RIGID, spawner_cfg=KitSpawnerCfg(kit_name=spec.name),
                  initial_pose=Pose(position_xyz=tuple(float(v) for v in spec.pos),
                                    rotation_xyzw=tuple(float(v) for v in spec.quat)))


def _tie_object(spec: Tie):
    from isaaclab.actuators import ImplicitActuatorCfg
    from isaaclab.assets import ArticulationCfg
    from isaaclab.sim.spawners.spawner_cfg import SpawnerCfg
    from isaaclab.sim.utils import clone
    from isaaclab.utils import configclass
    from isaaclab_arena.assets.object import Object
    from isaaclab_arena.assets.object_type import ObjectType
    from isaaclab_arena.utils.pose import Pose

    @configclass
    class TieSpawnerCfg(SpawnerCfg):
        func: object = clone(_spawn_tie)
        kit_name: str = ""

    class TieObject(Object):
        def _generate_articulation_cfg(self):
            actuators = {"bend": ImplicitActuatorCfg(joint_names_expr=[".*"], stiffness=BEND_EI / SEG, damping=BEND_DAMP,
                                                     armature=ARMATURE)}
            cfg = ArticulationCfg(prim_path=self.prim_path, spawn=self.spawner_cfg, actuators=actuators)
            return self._add_initial_pose_to_cfg(cfg)

    _SPECS[spec.name] = spec
    _PATHS.pop(spec.name, None)
    return TieObject(name=spec.name, object_type=ObjectType.ARTICULATION, spawner_cfg=TieSpawnerCfg(kit_name=spec.name),
                     initial_pose=Pose(position_xyz=tuple(float(v) for v in spec.pos),
                                       rotation_xyzw=tuple(float(v) for v in spec.quat)))


def _fixed_object(spec, spawn):
    from isaaclab.sim.spawners.spawner_cfg import SpawnerCfg
    from isaaclab.sim.utils import clone
    from isaaclab.utils import configclass
    from isaaclab_arena.assets.object import Object
    from isaaclab_arena.assets.object_type import ObjectType
    from isaaclab_arena.utils.pose import Pose

    @configclass
    class FixedSpawnerCfg(SpawnerCfg):
        func: object = clone(spawn)
        kit_name: str = ""

    _SPECS[spec.name] = spec
    _PATHS.pop(spec.name, None)
    return Object(name=spec.name, object_type=ObjectType.BASE, spawner_cfg=FixedSpawnerCfg(kit_name=spec.name),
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


def _lock_path(name: str) -> str:
    return f"{_PATHS[name]}/pawl"


def lock(environment, name: str, length: float) -> None:
    """The pawl of tie ``name`` holds ``length`` metres of tail: the strap's tip cannot come closer than that to the
    slot's way out. Made the first time, then only ever lengthened by the caller."""
    from isaaclab.sim.utils.stage import get_current_stage
    from pxr import Gf, UsdPhysics

    stage = get_current_stage()
    prim = stage.GetPrimAtPath(_lock_path(name))
    if not (prim and prim.IsValid()):
        joint = UsdPhysics.DistanceJoint.Define(stage, _lock_path(name))
        joint.CreateJointEnabledAttr().Set(False)
        joint.CreateBody0Rel().SetTargets([f"{_PATHS[name]}/head"])
        joint.CreateBody1Rel().SetTargets([f"{_PATHS[name]}/seg_{LINKS - 1}"])
        joint.CreateLocalPos0Attr().Set(Gf.Vec3f(0.0, 0.0, float(HEAD[2] / 2)))
        joint.CreateLocalRot0Attr().Set(Gf.Quatf(1.0))
        joint.CreateLocalPos1Attr().Set(Gf.Vec3f(float(SEG / 2), 0.0, 0.0))
        joint.CreateLocalRot1Attr().Set(Gf.Quatf(1.0))
        joint.CreateExcludeFromArticulationAttr().Set(True)
        joint.CreateCollisionEnabledAttr().Set(True)
        joint.CreateMaxDistanceAttr().Set(-1.0)
        joint.CreateMinDistanceAttr().Set(float(length))
        joint.CreateJointEnabledAttr().Set(True)
    else:
        prim.GetAttribute("physics:minDistance").Set(float(length))
        prim.GetAttribute("physics:jointEnabled").Set(True)
    _LOCK[name] = float(length)


def unlock(name: str) -> None:
    """Let the pawl go (before a reset puts the tie back)."""
    from isaaclab.sim.utils.stage import get_current_stage

    _LOCK.pop(name, None)
    if name not in _PATHS:
        return
    prim = get_current_stage().GetPrimAtPath(_lock_path(name))
    if prim and prim.IsValid():
        prim.GetAttribute("physics:jointEnabled").Set(False)


def _float(environment) -> None:
    """Cancel the weight of the inertia each tie part carries beyond its real mass (a constant upward force)."""
    import torch

    base = environment.unwrapped
    for spec in list(_SPECS.values()):
        if not isinstance(spec, Tie):
            continue
        art = base.scene[spec.name]
        names = list(art.body_names)
        force = torch.zeros((1, len(names), 3), device=art.device)
        real_head = float(spec.mass) * HEAD_SHARE
        real_link = float(spec.mass) * (1.0 - HEAD_SHARE) / LINKS
        for k, n in enumerate(names):
            extra = SIM_HEAD_MASS - real_head if n == "head" else SIM_LINK_MASS - real_link
            force[0, k, 2] = extra * GRAVITY
        art.permanent_wrench_composer.set_forces_and_torques_index(forces=force, torques=torch.zeros_like(force), is_global=True)


def _tie_state(environment, spec: Tie) -> TieState:
    base = environment.unwrapped
    art = base.scene[spec.name]
    origin = _origin(environment)
    names = list(art.body_names)
    pos = _np(art.data.body_pos_w)[0] - origin
    quat = _np(art.data.body_quat_w)[0]
    vel = _np(art.data.body_lin_vel_w)[0]
    idx = [names.index(f"seg_{i}") for i in range(LINKS)]
    h = names.index("head")
    pts = pos[idx]
    jn = list(art.joint_names)
    q = _np(art.data.joint_pos)[0]
    bends = np.array([q[jn.index(f"bend_{i}")] for i in range(LINKS)])
    return TieState(pos=pos[h], quat_xyzw=quat[h], lin_vel=vel[h], ang_vel=np.zeros(3), low=pts.min(0) - STRAP_W,
                    high=pts.max(0) + STRAP_W, points=pts, quats=quat[idx], bends=bends,
                    lock=float(_LOCK.get(spec.name, 0.0)))


def _bounds(pos, quat, size) -> tuple:
    half = np.asarray(size, float) / 2
    corners = np.array([[x, y, z] for x in (-half[0], half[0]) for y in (-half[1], half[1]) for z in (-half[2], half[2])])
    pts = corners @ _rotation(quat).T + np.asarray(pos, float)
    return pts.min(0), pts.max(0)


def _kit_state(environment, spec) -> KitState:
    if isinstance(spec, Tube):                               # fixed: it is where the task file put it
        pos, quat = np.asarray(spec.pos, float), np.asarray(spec.quat, float)
        low, high = _bounds(pos, quat, spec.size)
        return KitState(pos=pos, quat_xyzw=quat, lin_vel=np.zeros(3), ang_vel=np.zeros(3), low=low, high=high)
    asset = environment.unwrapped.scene[spec.name]
    pose = _np(asset.data.root_link_pose_w)[0]
    pos, quat = pose[:3] - _origin(environment), pose[3:7]
    vel = _np(asset.data.root_vel_w)[0] if hasattr(asset.data, "root_vel_w") else np.zeros(6)
    low, high = _bounds(pos, quat, spec.size)
    return KitState(pos=pos, quat_xyzw=quat, lin_vel=vel[:3], ang_vel=vel[3:6], low=low, high=high)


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


PALM_BACK = 0.065                       # a gripper's palm, this far back from its grasp point
FINGER_THICK = 0.012                    # a finger's outer face, this far out from its pad


def gripper_points(environment) -> list:
    """Points on each gripper that could be touching something, left gripper then right (world, relative to the env
    origin): along both fingers' inner and outer faces, from their tips back to the palm, and the palm's middle."""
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


# -- hooking yam_arena -------------------------------------------------------------------------------------------------

_STEP: list = []
_RESET: list = []
_ENV: dict = {"env": None}
_SPAWNERS = {Rod: _spawn_rod}


def on_step(fn):
    _STEP.append(fn)
    return fn


def on_reset(fn):
    _RESET.append(fn)
    return fn


def env():
    return _ENV["env"]


def _patch_scene(scene) -> None:
    if getattr(scene, "_tiekit_patched", False):
        return
    stock_object, stock_states = scene.task_object, scene.object_states

    def task_object(spec):
        if isinstance(spec, Tie):
            return _tie_object(spec)
        if isinstance(spec, Tube):
            return _fixed_object(spec, _spawn_tube)
        for kind, spawn in _SPAWNERS.items():
            if isinstance(spec, kind):
                return _rigid_object(spec, spawn)
        return stock_object(spec)

    def object_states(environment, names):
        mine = {n for n in names if isinstance(_SPECS.get(n), (Tie, Tube, Rod))}
        plain = [n for n in names if n not in mine]
        out = stock_states(environment, plain) if plain else {}
        for n in mine:
            spec = _SPECS[n]
            out[n] = _tie_state(environment, spec) if isinstance(spec, Tie) else _kit_state(environment, spec)
        return {n: out[n] for n in names}

    scene.task_object = task_object
    scene.object_states = object_states
    scene._tiekit_patched = True


def _patch_embodiment(module) -> None:
    cls = module.YamArenaEmbodiment
    if getattr(cls, "_tiekit_patched", False):
        return
    stock_step, stock_reset = cls._task_step, cls.reset

    def _task_step(self, *a, **k):
        _ENV["env"] = self._env
        _float(self._env)
        for fn in _STEP:
            fn(self._env)
        return stock_step(self, *a, **k)

    def reset(self, *a, **k):
        for name in list(_LOCK):                     # a pawl from the last trial lets go before the parts are put back
            try:
                unlock(name)
            except Exception as err:                 # noqa: BLE001
                print(f"[tiekit] pawl not released before the reset: {err!r}", file=sys.stderr, flush=True)
        obs = stock_reset(self, *a, **k)
        _ENV["env"] = self._env
        _float(self._env)
        for fn in _RESET:
            fn(self._env)
        return obs

    cls._task_step, cls.reset = _task_step, reset
    cls._tiekit_patched = True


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
