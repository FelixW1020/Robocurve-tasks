

# -- spawning ----------------------------------------------------------------------------------------------------------

_SPECS: dict = {}
_PATHS: dict = {}                      # where each kit object's prim was spawned


def _start(cfg, prim_path, translation, orientation, iterations=None, fixed=False, friction=FRICTION):
    spec = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    a.body(prim_path, float(spec.mass), iterations=iterations, fixed=fixed)
    return spec, a, a.mat("part", *friction)


def _spawn_door(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a, m = _start(cfg, prim_path, translation, orientation, fixed=True)
    a.pieces(f"{prim_path}/p", door_pieces(), m, rough=0.5)
    return a.root


def _spawn_rod(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a, m = _start(cfg, prim_path, translation, orientation, iterations=32)
    a.pieces(f"{prim_path}/p", rod_pieces(), m, rough=0.35)
    return a.root


def _spawn_handle(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a, m = _start(cfg, prim_path, translation, orientation, iterations=32, friction=(0.8, 0.7))
    a.pieces(f"{prim_path}/p", handle_pieces(), m, rough=0.4, patch=PAD_PATCH)
    return a.root


def _spawn_keeper(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a, m = _start(cfg, prim_path, translation, orientation, iterations=32)
    a.body(prim_path, float(spec.mass), ang_damp=3.0, iterations=32)
    a.pieces(f"{prim_path}/p", keeper_pieces(), m, rough=0.35)
    return a.root


# -- joints ------------------------------------------------------------------------------------------------------------

def _joints() -> dict:
    """name -> (body0, body1, the joint's place in body0, axis, lower, upper, drag, bodies collide)."""
    out = {}
    for n, s in _SPECS.items():
        if n not in _PATHS:
            continue
        if isinstance(s, Rod) and s.door in _PATHS:
            out[f"turn_{n}"] = (s.door, n, ROD_AT, "Z", -110.0, 3.0, ROD_DRAG, True)
        elif isinstance(s, Handle) and s.rod in _PATHS:
            out[f"lift_{n}"] = (s.rod, n, PIN_AT_ROD, "X", -LIFT_MAX, 0.0, LIFT_DRAG, False)
        elif isinstance(s, Keeper) and s.door in _PATHS:
            out[f"flip_{n}"] = (s.door, n, KEEP_AT, "X", 0.0, FLIP_OPEN, KEEP_DRAG, True)
    return out


def _joint_path(name: str, body: str) -> str:
    return f"{_PATHS[body]}/{name}_joint"


def _author(name: str, spec: tuple) -> None:
    """Author one pin: disabled first, its frames set, enabled last."""
    from isaaclab.sim.utils.stage import get_current_stage
    from pxr import Gf, UsdPhysics

    body0, body1, at, axis, lower, upper, drag, collide = spec
    stage = get_current_stage()
    joint = UsdPhysics.RevoluteJoint.Define(stage, _joint_path(name, body0))
    joint.CreateJointEnabledAttr().Set(False)
    joint.CreateBody0Rel().SetTargets([_PATHS[body0]])
    joint.CreateBody1Rel().SetTargets([_PATHS[body1]])
    joint.CreateLocalPos0Attr().Set(Gf.Vec3f(*(float(v) for v in at)))
    joint.CreateLocalRot0Attr().Set(Gf.Quatf(1.0))
    joint.CreateLocalPos1Attr().Set(Gf.Vec3f(0.0, 0.0, 0.0))
    joint.CreateLocalRot1Attr().Set(Gf.Quatf(1.0))
    joint.CreateExcludeFromArticulationAttr().Set(True)
    joint.CreateCollisionEnabledAttr().Set(bool(collide))
    joint.CreateAxisAttr().Set(axis)
    joint.CreateLowerLimitAttr().Set(float(lower))
    joint.CreateUpperLimitAttr().Set(float(upper))
    drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), "angular")     # dry friction: a stiff damper that tops out
    drive.CreateTypeAttr().Set("force")
    drive.CreateStiffnessAttr().Set(0.0)
    drive.CreateDampingAttr().Set(1.0)
    drive.CreateMaxForceAttr().Set(float(drag))
    drive.CreateTargetVelocityAttr().Set(0.0)
    joint.CreateJointEnabledAttr().Set(True)       # last write, after the frames


