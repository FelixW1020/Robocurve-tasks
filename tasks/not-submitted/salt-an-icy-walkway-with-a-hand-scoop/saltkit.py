"""Parts for the walkway-salting task: a cast-aluminium hand scoop and loose grains of rock salt.

What a task file can list in ``OBJECTS`` (both are Box subclasses so the loader accepts them):

``Scoop``   A 5 oz one-piece cast-aluminium scoop, 18.3 cm long: a bowl 12.1 cm long and 6 cm wide, open at its lip,
            and a handle 1.7 x 1.4 cm. Free. Its ``pos`` is the middle of the handle (where a hand holds it); its own
            x runs along the scoop toward the lip, its z is up when the scoop lies on its floor.
``Grain``   One grain of coarse rock salt: a 4 mm cube. Free. Its ``pos`` is its centre.

The walk (two patio stones), the strip of turf and the scoop's rest (two stacked bricks) are plain fixed ``Box``
objects made in the task file.

Every shape is built from numbers in NumPy when the task file is read, so the same numbers serve the scene, the
scoring and the offline checks. Isaac Sim is reached only when the scene is built.

The structure follows the kits used by tasks already in this repository (Box subclasses so the loader accepts the
parts, custom spawners, hooks installed through ``sys.meta_path``).
"""

from __future__ import annotations

import importlib.abc
import importlib.util
import math
import sys
from dataclasses import dataclass, field

import numpy as np
from yam_arena.task_file import Box, ObjectState

# -- the scoop (m): a 5 oz one-piece cast-aluminium scoop, sizes from its maker's page ----------------------------------
S_LEN = 0.183                  # overall length ("Length (CM) 18.3")
BOWL_L = 0.121                 # "Bowl Depth (CM) 12.1"
BOWL_W = 0.060                 # "Bowl Width (CM) 6"
S_H = 0.040                    # "Height (CM) 4"
HANDLE_W, HANDLE_H = 0.017, 0.014   # "Handle Width (CM) 1.7", "Handle Height (CM) 1.4"
HANDLE_L = S_LEN - BOWL_L      # 6.2 cm
GRIP = HANDLE_L / 2            # the scoop's origin is the middle of the handle, this far from the handle's end
BACK_X = HANDLE_L - GRIP       # the outside of the bowl's back wall, ahead of the origin
LIP_X = BACK_X + BOWL_L        # the lip, ahead of the origin
WALL = 0.003                   # wall and floor thickness as modelled (the casting is about 2 mm: an estimate)
AXIS_UP = 0.026                # the handle's axis above the bowl's underside (an estimate)
SIDE_H = (0.040, 0.030, 0.018) # the side walls' height over the rear, middle and front thirds (the taper is an estimate)
S_MASS = 0.080                 # kg (an estimate; the maker's case of 24 weighs 4.8 lb, so 91 g each at most)
ALU = (0.40, 0.35)             # rock salt on bare aluminium (an estimate)
RUBBER = (0.90, 0.80)          # the handle against a gripper's rubber pad (an estimate)
PAD_PATCH = 0.008              # radius of the patch over which a rubber pad meets the handle (an estimate)

# -- a grain of rock salt ---------------------------------------------------------------------------------------------
GRAIN = 0.004                  # a cube this size (an estimate inside the graded range: most of the salt passes a
                               # 3/8 in sieve and much of it is held on a No. 8, 2.36 mm)
SALT_DENSITY = 2160.0          # kg/m3, halite (a handbook value, not from a fetched page)
GRAIN_MASS = SALT_DENSITY * GRAIN ** 3      # 0.138 g
GRAIN_ON_STONE = (0.60, 0.50)  # salt on concrete and on turf (an estimate)
GRAIN_BOUNCE = 0.15            # (an estimate)

SILVER = (0.78, 0.79, 0.80)
SALT_WHITE = (0.93, 0.93, 0.90)
PALM_BACK = 0.065
FINGER_THICK = 0.012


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


def place(pos, quat, local) -> np.ndarray:
    """A point given in a part's own frame, in the world."""
    return np.asarray(pos, float) + _rotation(quat) @ np.asarray(local, float)


def to_local(point, pos, quat) -> np.ndarray:
    return _rotation(quat).T @ (np.asarray(point, float) - np.asarray(pos, float))


def _obb(points, centre, rot, size) -> np.ndarray:
    """Signed distance from each point to a box of ``size`` at ``centre`` with its edges along the columns of ``rot``."""
    q = np.abs((np.asarray(points, float).reshape(-1, 3) - centre) @ rot) - np.asarray(size, float) / 2
    return np.linalg.norm(np.maximum(q, 0.0), axis=1) + np.minimum(q.max(axis=1), 0.0)



def scoop_boards() -> list:
    """The scoop as boxes in its own frame: (tag, centre, size)."""
    zb = -AXIS_UP
    mid = (BACK_X + LIP_X) / 2
    out = [("handle", (0.0, 0.0, 0.0), (HANDLE_L, HANDLE_W, HANDLE_H)),
           ("floor", (mid, 0.0, zb + WALL / 2), (BOWL_L, BOWL_W, WALL)),
           ("back", (BACK_X + WALL / 2, 0.0, zb + S_H / 2), (WALL, BOWL_W, S_H))]
    seg = BOWL_L / len(SIDE_H)
    for k, h in enumerate(SIDE_H):
        for s, tag in ((1.0, "l"), (-1.0, "r")):
            out.append((f"side_{tag}{k}", (BACK_X + (k + 0.5) * seg, s * (BOWL_W / 2 - WALL / 2), zb + h / 2), (seg, WALL, h)))
    return out


def in_scoop(point, pos, quat) -> bool:
    """Is a point inside the scoop's bowl (between its walls, above its floor, behind its lip)?"""
    p = to_local(point, pos, quat)
    return bool(BACK_X - 0.002 <= p[0] <= LIP_X + 0.002 and abs(p[1]) <= BOWL_W / 2 and -AXIS_UP - 0.002 <= p[2] <= -AXIS_UP + S_H + 0.010)


def scoop_distance(points, pos, quat) -> float:
    """Least distance from any of ``points`` to the scoop's bounding box (0 inside it)."""
    lo = np.array([-GRIP, -BOWL_W / 2, -AXIS_UP])
    hi = np.array([LIP_X, BOWL_W / 2, -AXIS_UP + S_H])
    local = (np.atleast_2d(points) - np.asarray(pos, float)) @ _rotation(quat)
    d = np.maximum(np.maximum(lo - local, local - hi), 0.0)
    return float(np.linalg.norm(d, axis=1).min())


def grain_grid(count: int) -> list:
    """Where the grains start, in the scoop's frame: one layer on the rear of the floor. The rows across the bowl are
    slanted, so that no two grains are the same distance from the lip."""
    per_row = 7
    pitch_y = (BOWL_W - 2 * WALL - GRAIN - 0.002) / (per_row - 1)
    pitch_x = GRAIN + 0.0025
    out = []
    for k in range(count):
        row, col = divmod(k, per_row)
        x = BACK_X + WALL + GRAIN / 2 + 0.002 + row * pitch_x + col * pitch_x / per_row
        y = -(per_row - 1) / 2 * pitch_y + col * pitch_y
        out.append(np.array([x, y, -AXIS_UP + WALL + GRAIN / 2 + 0.0004]))
    return out


# -- the parts -----------------------------------------------------------------------------------------------------------

class _Part(Box):
    def _check(self) -> None:
        if not self.name.isidentifier():
            raise ValueError(f"object name {self.name!r} must be a Python identifier")


@dataclass(frozen=True)
class Scoop(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Grain(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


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

    def body(self, path, mass, lin_damp=0.05, ang_damp=0.1, iterations=None, depen=0.3):
        from pxr import PhysxSchema, UsdPhysics

        prim = self.UsdGeom.Xform.Define(self.stage, path).GetPrim()
        UsdPhysics.RigidBodyAPI.Apply(prim)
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

    def bar(self, path, centre, size, look, mat=None, offset=0.0008, patch=0.0):
        """A box of ``size`` at ``centre``: a box collider (thin plates cannot be cooked as convex hulls for the GPU
        pipeline, and then collide with nothing)."""
        from isaaclab.sim.utils import bind_visual_material

        cube = self.UsdGeom.Cube.Define(self.stage, path)
        cube.CreateSizeAttr(1.0)
        cube.AddTranslateOp().Set(self.Gf.Vec3d(*(float(v) for v in centre)))
        cube.AddScaleOp().Set(self.Gf.Vec3f(*(float(v) for v in size)))
        prim = cube.GetPrim()
        if look:
            bind_visual_material(str(prim.GetPath()), look, stage=self.stage)
        if mat:
            self._collide(prim, mat, offset, patch)
        return prim

    def pill(self, path, length, radius, look, mat=None, offset=0.0008):
        """A capsule along x, ``length`` overall."""
        from isaaclab.sim.utils import bind_visual_material

        cap = self.UsdGeom.Capsule.Define(self.stage, path)
        cap.CreateAxisAttr("X")
        cap.CreateHeightAttr(float(length - 2 * radius))
        cap.CreateRadiusAttr(float(radius))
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


def _spawn_scoop(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, iterations=32)
    metal, grip = a.mat("alu", *ALU), a.mat("grip", *RUBBER)
    look = a.look(SILVER, rough=0.35, metal=0.8)
    for tag, centre, size in scoop_boards():
        if tag == "handle":
            a.bar(f"{prim_path}/{tag}", centre, size, look, grip, patch=PAD_PATCH)
        else:
            a.bar(f"{prim_path}/{tag}", centre, size, look, metal, offset=0.0005)
    return a.root


def _spawn_grain(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, iterations=16, lin_damp=0.02, ang_damp=0.05, depen=0.5)
    a.bar(f"{prim_path}/cube", (0.0, 0.0, 0.0), (GRAIN, GRAIN, GRAIN), a.look(SALT_WHITE, rough=0.5),
          a.mat("salt", *GRAIN_ON_STONE, bounce=GRAIN_BOUNCE), offset=0.0005)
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


_SPAWNERS = {Scoop: _spawn_scoop, Grain: _spawn_grain}
_BOUNDS: dict = {}


def _points_of(spec) -> np.ndarray:
    if isinstance(spec, Scoop):
        return np.array([[-GRIP, -BOWL_W / 2, -AXIS_UP], [LIP_X, BOWL_W / 2, -AXIS_UP + S_H]])
    return np.array([[-GRAIN / 2] * 3, [GRAIN / 2] * 3])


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
    if getattr(scene, "_saltkit_patched", False):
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
    scene._saltkit_patched = True


def _patch_embodiment(module) -> None:
    cls = module.YamArenaEmbodiment
    if getattr(cls, "_saltkit_patched", False):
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
        return obs

    cls._task_step, cls.reset = _task_step, reset
    cls._saltkit_patched = True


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
