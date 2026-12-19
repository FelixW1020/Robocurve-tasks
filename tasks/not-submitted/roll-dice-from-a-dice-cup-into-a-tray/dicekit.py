"""Parts for the dice-cup task: a dice cup, loose dice, and a dice tray.

What a task file can list in ``OBJECTS`` (both are Box subclasses so the loader accepts them):

``Cup``   The dice cup: a thick-walled round cup, free. Its ``pos`` is the middle of the cup (on its axis, half way
          up); its own z runs along the axis toward the mouth.
``Die``   One die: a cube, free. Its ``pos`` is its centre.

The tray is five fixed boards (plain ``Box`` objects): see ``tray_boards``.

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

# -- the cup (m) ---------------------------------------------------------------------------------------------------------
CUP_OD = 0.0762                # 3 in across the outside (two retailers' listings of one maker's plastic dice cup)
CUP_ID = 0.05715               # 2-1/4 in across the inside (the same listings)
CUP_H = 0.1016                 # 4 in tall (the same listings)
CUP_FLOOR = 0.008              # thickness of the cup's bottom (an estimate)
CUP_LINING = 0.0015            # the cloth lining, the inner part of the wall (an estimate)
CUP_MASS = 0.110               # kg (an estimate: no listing gives the cup's weight)
CUP_SIDES = 16                 # the round wall is built as this many flat staves
CUP_PLASTIC = (0.90, 0.80)     # the cup's outside against a gripper's rubber pad (an estimate)
CUP_FELT = (0.45, 0.40)        # a die on the cloth lining (an estimate)
CUP_BOUNCE = 0.10              # (an estimate)
PAD_PATCH = 0.008              # radius of the patch over which a rubber pad meets the cup's side (an estimate)

# -- a die ---------------------------------------------------------------------------------------------------------------
DIE = 0.016                    # a standard 16 mm six-sided die
DIE_MASS = 0.004               # kg: "0.15 oz", "4 g" on a maker's page for a 16 mm plastic die
DIE_FRICTION = (0.40, 0.35)    # plastic on the table, on leatherette and on another die (an estimate)
DIE_BOUNCE = 0.30              # (an estimate)

# -- the tray ------------------------------------------------------------------------------------------------------------
TRAY_L, TRAY_W = 0.343, 0.165  # 13.5 x 6.5 in outside (a retailer's listing of a padded rolling tray)
TRAY_WALL_H = 0.0254           # "a one inch wall": taken as the wall's height above the rolling surface
TRAY_WALL = 0.010              # wall thickness (an estimate)
TRAY_FLOOR = 0.005             # the padded floor's thickness (an estimate)
TRAY_FRICTION = (0.55, 0.50)   # padded leatherette (an estimate)
TRAY_BOUNCE = 0.10             # (an estimate)

CUP_BLACK = (0.10, 0.10, 0.11)
FELT_GREEN = (0.10, 0.36, 0.20)
DIE_WHITE = (0.96, 0.96, 0.93)
PIP = (0.05, 0.05, 0.05)
TRAY_BROWN = (0.30, 0.19, 0.12)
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


def cup_boards() -> list:
    """The cup in its own frame: (tag, centre, size, turn about z in radians). Each stave of the wall is an outer board
    (the plastic the grippers meet) and an inner board (the cloth lining the dice meet); the bottom is a square board
    under the staves, lined on top."""
    out = []
    n = CUP_SIDES
    r_out, r_in = CUP_OD / 2, CUP_ID / 2
    width = 2 * r_out * math.tan(math.pi / n) + 0.0004
    shell_t = r_out - r_in - CUP_LINING
    wall_h = CUP_H - CUP_FLOOR
    zc = CUP_FLOOR / 2
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        ro = r_in + CUP_LINING + shell_t / 2
        ri = r_in + CUP_LINING / 2
        out.append((f"stave_{k:02d}", (ro * c, ro * s, zc), (shell_t, width, wall_h), a))
        out.append((f"lining_{k:02d}", (ri * c, ri * s, zc), (CUP_LINING, 2 * (r_in + CUP_LINING) * math.tan(math.pi / n) + 0.0004, wall_h), a))
    side = CUP_OD / math.sqrt(2) + 0.004
    out.append(("bottom", (0.0, 0.0, -CUP_H / 2 + (CUP_FLOOR - CUP_LINING) / 2), (side, side, CUP_FLOOR - CUP_LINING), 0.0))
    out.append(("lining_bottom", (0.0, 0.0, -CUP_H / 2 + CUP_FLOOR - CUP_LINING / 2), (side, side, CUP_LINING), 0.0))
    return out


def cup_points(n: int = 24) -> np.ndarray:
    """Points round the cup's rim and round its base, in its own frame (for where its lowest point is)."""
    a = np.linspace(0.0, 2 * math.pi, n, endpoint=False)
    ring = np.column_stack([np.cos(a) * CUP_OD / 2, np.sin(a) * CUP_OD / 2])
    return np.vstack([np.column_stack([ring, np.full(n, CUP_H / 2)]), np.column_stack([ring, np.full(n, -CUP_H / 2)])])


def in_cup(point, cup_pos, cup_quat) -> bool:
    """A point is inside the cup: within its outside radius, between its base and its rim."""
    p = to_local(point, cup_pos, cup_quat)
    return bool(math.hypot(p[0], p[1]) <= CUP_OD / 2 and abs(p[2]) <= CUP_H / 2)


def cup_tilt(cup_quat) -> float:
    """Degrees between the cup's axis (toward the mouth) and straight up."""
    return math.degrees(math.acos(float(np.clip(_rotation(cup_quat)[2, 2], -1.0, 1.0))))


def cup_distance(points, cup_pos, cup_quat) -> float:
    """The least distance from any of ``points`` (world) to the cup's outline (a solid cylinder)."""
    p = (np.asarray(points, float).reshape(-1, 3) - np.asarray(cup_pos, float)) @ _rotation(cup_quat)
    dr = np.hypot(p[:, 0], p[:, 1]) - CUP_OD / 2
    dz = np.abs(p[:, 2]) - CUP_H / 2
    outside = np.hypot(np.maximum(dr, 0.0), np.maximum(dz, 0.0))
    return float((outside + np.minimum(np.maximum(dr, dz), 0.0)).min())


def tray_frame(centre_xy, yaw: float = 0.0) -> tuple:
    """The tray's centre on the table and the rotation that takes its own axes (x along its length) to the world."""
    return np.array([float(centre_xy[0]), float(centre_xy[1]), 0.0]), _rz(yaw)


def tray_boards(centre_xy, yaw: float = 0.0) -> list:
    """The tray as five boards: (tag, centre above the table, size, yaw). Its length runs along its own x."""
    c, rot = tray_frame(centre_xy, yaw)
    il, iw = TRAY_L - 2 * TRAY_WALL, TRAY_W - 2 * TRAY_WALL
    h = TRAY_FLOOR + TRAY_WALL_H
    parts = [("floor", (0.0, 0.0, TRAY_FLOOR / 2), (TRAY_L, TRAY_W, TRAY_FLOOR)),
             ("end_a", (-(il + TRAY_WALL) / 2, 0.0, TRAY_FLOOR + TRAY_WALL_H / 2), (TRAY_WALL, TRAY_W, TRAY_WALL_H)),
             ("end_b", ((il + TRAY_WALL) / 2, 0.0, TRAY_FLOOR + TRAY_WALL_H / 2), (TRAY_WALL, TRAY_W, TRAY_WALL_H)),
             ("side_a", (0.0, -(iw + TRAY_WALL) / 2, TRAY_FLOOR + TRAY_WALL_H / 2), (il, TRAY_WALL, TRAY_WALL_H)),
             ("side_b", (0.0, (iw + TRAY_WALL) / 2, TRAY_FLOOR + TRAY_WALL_H / 2), (il, TRAY_WALL, TRAY_WALL_H))]
    assert h > 0
    return [(tag, c + rot @ np.array(p), size, yaw) for tag, p, size in parts]


def tray_local(point, centre_xy, yaw: float = 0.0) -> np.ndarray:
    """A world point (heights above the table) in the tray's own frame: x along its length, z above the table."""
    c, rot = tray_frame(centre_xy, yaw)
    return rot.T @ (np.asarray(point, float) - c)


def in_tray(point, centre_xy, yaw: float = 0.0, margin: float = 0.0) -> bool:
    """A point (heights above the table) is in the tray: over its floor, inside its walls, and below their top."""
    p = tray_local(point, centre_xy, yaw)
    return bool(abs(p[0]) <= TRAY_L / 2 - TRAY_WALL - margin and abs(p[1]) <= TRAY_W / 2 - TRAY_WALL - margin
                and 0.0 <= p[2] <= TRAY_FLOOR + TRAY_WALL_H)


def over_tray(point, centre_xy, yaw: float = 0.0) -> bool:
    """A point's footprint is on the tray (walls included)."""
    p = tray_local(point, centre_xy, yaw)
    return bool(abs(p[0]) <= TRAY_L / 2 and abs(p[1]) <= TRAY_W / 2)


def die_flat(die_quat, tol_deg: float = 5.0) -> bool:
    """A die lies flat: one of its faces is within ``tol_deg`` of level."""
    rot = _rotation(die_quat)
    return bool(np.abs(rot[2, :]).max() >= math.cos(math.radians(tol_deg)))


def die_top(die_quat) -> int:
    """Which face of the die is uppermost: 1..6 (opposite faces sum to seven; +x 1, +y 2, +z 3)."""
    rot = _rotation(die_quat)
    k = int(np.argmax(np.abs(rot[2, :])))
    return (1, 2, 3)[k] if rot[2, k] > 0 else (6, 5, 4)[k]


# -- the parts -----------------------------------------------------------------------------------------------------------

class _Part(Box):
    def _check(self) -> None:
        if not self.name.isidentifier():
            raise ValueError(f"object name {self.name!r} must be a Python identifier")


@dataclass(frozen=True)
class Cup(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Die(_Part):
    quat: tuple = (0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True)
class Board(_Part):
    """A fixed board turned about the vertical (a tray wall)."""

    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    friction: tuple = (0.5, 0.5)
    bounce: float = 0.0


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
        api = UsdPhysics.RigidBodyAPI.Apply(prim)
        if fixed:
            api.CreateKinematicEnabledAttr(True)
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

    def bar(self, path, centre, size, look, mat=None, offset=0.001, patch=0.0, turn=0.0):
        """A box of ``size`` at ``centre``, turned ``turn`` radians about z: a box collider."""
        from isaaclab.sim.utils import bind_visual_material

        cube = self.UsdGeom.Cube.Define(self.stage, path)
        cube.CreateSizeAttr(1.0)
        cube.AddTranslateOp().Set(self.Gf.Vec3d(*(float(v) for v in centre)))
        if turn:
            cube.AddRotateZOp().Set(float(math.degrees(turn)))
        cube.AddScaleOp().Set(self.Gf.Vec3f(*(float(v) for v in size)))
        prim = cube.GetPrim()
        if look:
            bind_visual_material(str(prim.GetPath()), look, stage=self.stage)
        if mat:
            self._collide(prim, mat, offset, patch)
        return prim

    def dot(self, path, centre, radius, look):
        """A pip: a small flattened sphere, seen but not felt."""
        from isaaclab.sim.utils import bind_visual_material

        s = self.UsdGeom.Sphere.Define(self.stage, path)
        s.CreateRadiusAttr(float(radius))
        s.AddTranslateOp().Set(self.Gf.Vec3d(*(float(v) for v in centre)))
        bind_visual_material(str(s.GetPrim().GetPath()), look, stage=self.stage)
        return s.GetPrim()


# -- spawning ----------------------------------------------------------------------------------------------------------

_SPECS: dict = {}
_PATHS: dict = {}                      # where each kit object's prim was spawned


def _start(cfg, prim_path, translation, orientation, mass=None, **kw):
    spec = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    a.body(prim_path, float(spec.mass if mass is None else mass), **kw)
    return spec, a


def _spawn_cup(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, iterations=32)
    shell, felt = a.mat("shell", *CUP_PLASTIC), a.mat("felt", *CUP_FELT, bounce=CUP_BOUNCE)
    black, green = a.look(CUP_BLACK, rough=0.5), a.look(FELT_GREEN, rough=0.9)
    for tag, centre, size, turn in cup_boards():
        lining = tag.startswith("lining")
        a.bar(f"{prim_path}/{tag}", centre, size, green if lining else black, felt if lining else shell,
              patch=0.0 if lining else PAD_PATCH, turn=turn)
    return a.root


PIPS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (-1, 1), (1, -1), (1, 1)],
        5: [(-1, -1), (-1, 1), (0, 0), (1, -1), (1, 1)], 6: [(-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1)]}
FACES = {1: (0, 1.0), 6: (0, -1.0), 2: (1, 1.0), 5: (1, -1.0), 3: (2, 1.0), 4: (2, -1.0)}    # face value: (axis, side)


def pip_points() -> list:
    """Where the pips are, in a die's own frame."""
    out = []
    step = DIE * 0.26
    for value, (axis, side) in FACES.items():
        others = [k for k in range(3) if k != axis]
        for u, v in PIPS[value]:
            p = [0.0, 0.0, 0.0]
            p[axis] = side * DIE / 2
            p[others[0]], p[others[1]] = u * step, v * step
            out.append(tuple(p))
    return out


def _spawn_die(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, iterations=16, lin_damp=0.02, ang_damp=0.05, depen=1.0)
    a.bar(f"{prim_path}/cube", (0.0, 0.0, 0.0), (DIE, DIE, DIE), a.look(DIE_WHITE, rough=0.35),
          a.mat("die", *DIE_FRICTION, bounce=DIE_BOUNCE))
    black = a.look(PIP, rough=0.4)
    for k, p in enumerate(pip_points()):
        a.dot(f"{prim_path}/pip_{k:02d}", p, DIE * 0.085, black)
    return a.root


def _spawn_board(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, fixed=True)
    a.bar(f"{prim_path}/board", (0.0, 0.0, 0.0), spec.size, a.look(spec.color, rough=0.8),
          a.mat("board", *spec.friction, bounce=spec.bounce))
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


_SPAWNERS = {Cup: _spawn_cup, Die: _spawn_die, Board: _spawn_board}


def _local_bounds(spec) -> tuple:
    if isinstance(spec, Cup):
        return np.array([-CUP_OD / 2, -CUP_OD / 2, -CUP_H / 2]), np.array([CUP_OD / 2, CUP_OD / 2, CUP_H / 2])
    half = np.asarray(spec.size, float) / 2
    return -half, half


# -- run time ----------------------------------------------------------------------------------------------------------

def _t(x):
    return getattr(x, "torch", x)


def _np(x) -> np.ndarray:
    if hasattr(x, "numpy") and not hasattr(x, "detach"):
        return np.asarray(x.numpy(), dtype=np.float64)
    return _t(x).detach().cpu().numpy().astype(np.float64)


def _origin(environment) -> np.ndarray:
    return _np(environment.unwrapped.scene.env_origins[0])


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
    if getattr(scene, "_dicekit_patched", False):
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
    scene._dicekit_patched = True


def _patch_embodiment(module) -> None:
    cls = module.YamArenaEmbodiment
    if getattr(cls, "_dicekit_patched", False):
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
    cls._dicekit_patched = True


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
