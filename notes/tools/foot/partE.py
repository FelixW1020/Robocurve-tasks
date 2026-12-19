# -- spawning ----------------------------------------------------------------------------------------------------------

_SPECS: dict = {}
_PATHS: dict = {}                      # where each kit object's prim was spawned


def _start(cfg, prim_path, translation, orientation, iterations=None, fixed=False):
    spec = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    a.body(prim_path, float(spec.mass), iterations=iterations, fixed=fixed)
    return spec, a, a.mat("part", *FRICTION)


def _spawn_chair(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a, m = _start(cfg, prim_path, translation, orientation, fixed=True)
    a.pieces(f"{prim_path}/p", chair_pieces(), m, rough=0.45)
    return a.root


def _spawn_manikin(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a, m = _start(cfg, prim_path, translation, orientation, fixed=True)
    a.pieces(f"{prim_path}/p", manikin_pieces(), m, rough=0.7)
    return a.root


def _spawn_leg(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a, m = _start(cfg, prim_path, translation, orientation, iterations=32)
    a.pieces(f"{prim_path}/p", leg_pieces(), m, rough=0.7)
    return a.root


def _spawn_plate(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a, m = _start(cfg, prim_path, translation, orientation, iterations=32)
    a.pieces(f"{prim_path}/p", plate_pieces(spec.side), m, rough=0.8)
    return a.root


# -- joints ------------------------------------------------------------------------------------------------------------

def _joints() -> dict:
    """name -> (the fixed body's name, the loose part's name, the anchor in the fixed body, the hinge's axis, friction
    torque, limits in degrees about that axis)."""
    out = {}
    for name, spec in _SPECS.items():
        if name not in _PATHS:
            continue
        if isinstance(spec, Leg) and spec.body in _PATHS:
            out[f"knee_{name}"] = (spec.body, name, (0.0, spec.side * KNEE_Y, 0.0), "Y", KNEE_DRAG, KNEE_FREE)
        if isinstance(spec, Plate) and spec.chair in _PATHS:
            lim = (-PLATE_UP, 0.0) if spec.side > 0 else (0.0, PLATE_UP)
            out[f"hinge_{name}"] = (spec.chair, name, tuple(hinge_in_chair(spec.side)), "X", PLATE_DRAG, lim)
    return out


def _joint_path(name: str, fixed: str) -> str:
    return f"{_PATHS[fixed]}/{name}_joint"


def _author(name: str, spec: tuple) -> None:
    """Author one hinge: disabled first, its frames set, enabled last."""
    from isaaclab.sim.utils.stage import get_current_stage
    from pxr import Gf, UsdPhysics

    fixed, loose, anchor, axis, drag, limits = spec
    # Both anchors are fixed points of their parts (the hinge sits at the loose part's own origin), so the hinge is the
    # same wherever the reset left the parts; its zero is the pose in which both parts' axes agree.
    stage = get_current_stage()
    joint = UsdPhysics.RevoluteJoint.Define(stage, _joint_path(name, fixed))
    joint.CreateJointEnabledAttr().Set(False)
    joint.CreateBody0Rel().SetTargets([_PATHS[fixed]])
    joint.CreateBody1Rel().SetTargets([_PATHS[loose]])
    joint.CreateLocalPos0Attr().Set(Gf.Vec3f(*(float(v) for v in anchor)))
    joint.CreateLocalRot0Attr().Set(Gf.Quatf(1.0))
    joint.CreateLocalPos1Attr().Set(Gf.Vec3f(0.0, 0.0, 0.0))
    joint.CreateLocalRot1Attr().Set(Gf.Quatf(1.0))
    joint.CreateExcludeFromArticulationAttr().Set(True)
    joint.CreateCollisionEnabledAttr().Set(False)
    joint.CreateAxisAttr().Set(axis)
    joint.CreateLowerLimitAttr().Set(float(limits[0]))
    joint.CreateUpperLimitAttr().Set(float(limits[1]))
    drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), "angular")     # dry friction: a stiff damper that tops out
    drive.CreateTypeAttr().Set("force")
    drive.CreateStiffnessAttr().Set(0.0)
    drive.CreateDampingAttr().Set(1.0)
    drive.CreateMaxForceAttr().Set(float(drag))
    drive.CreateTargetVelocityAttr().Set(0.0)
    joint.CreateJointEnabledAttr().Set(True)       # last write, after the frames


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


_SPAWNERS = {Chair: _spawn_chair, Manikin: _spawn_manikin, Leg: _spawn_leg, Plate: _spawn_plate}
_BOUNDS: dict = {}


def _points_of(spec) -> np.ndarray:
    if isinstance(spec, Chair):
        return np.vstack([p[0] for p in chair_pieces()])
    if isinstance(spec, Manikin):
        return np.vstack([p[0] for p in manikin_pieces()])
    if isinstance(spec, Plate):
        return np.vstack([p[0] for p in plate_pieces(spec.side)])
    return np.vstack([p[0] for p in leg_pieces()])


