# -- spawning ----------------------------------------------------------------------------------------------------------

_SPECS: dict = {}
_PATHS: dict = {}                      # where each kit object's prim was spawned


def _start(cfg, prim_path, translation, orientation, iterations=None, lin_damp=0.05, ang_damp=0.1, com=None, fixed=False):
    spec = _SPECS[cfg.kit_name]
    _PATHS[spec.name] = prim_path
    a = _Author(prim_path, translation, orientation)
    a.body(prim_path, float(spec.mass), iterations=iterations, lin_damp=lin_damp, ang_damp=ang_damp, com=com, fixed=fixed)
    return spec, a


def _draw(a, prim_path, pieces, looks, mat, patch=0.0, offset=0.0006) -> None:
    for n, p in enumerate(pieces):
        path, look = f"{prim_path}/p_{n}", looks[p[-1]]
        if p[0] == "hull":
            a.hull(path, p[1], look, mat, offset=offset, patch=patch)
        elif p[0] == "bar":
            a.bar(path, p[1], p[2], p[3], look, mat, offset=offset, patch=patch)
        else:
            a.wire(path, p[1], p[2], p[3], look, mat, offset=offset, patch=patch)


def _steel(a) -> dict:
    return {"steel": a.look(STEEL, rough=0.3, metal=0.9), "frame": a.look(FRAME, rough=0.6), "rubber": a.look(RUBBER, rough=0.8)}


def _spawn_outlet(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, fixed=True)
    _draw(a, prim_path, pieces_of(spec), _steel(a), a.mat("part", *FRICTION))
    return a.root


def _spawn_elbow(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, iterations=32, ang_damp=0.3, com=ELBOW_COM)
    _draw(a, prim_path, pieces_of(spec), _steel(a), a.mat("part", *FRICTION), patch=PAD_PATCH)
    return a.root


def _spawn_gasket(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    spec, a = _start(cfg, prim_path, translation, orientation, iterations=32, ang_damp=0.5)
    _draw(a, prim_path, pieces_of(spec), _steel(a), a.mat("rubber", *GRIPPY), patch=PAD_PATCH)
    return a.root


def _spawn_loose(prim_path: str, cfg, translation=None, orientation=None, **kwargs):
    from pxr import UsdPhysics

    spec, a = _start(cfg, prim_path, translation, orientation, iterations=32, ang_damp=0.3)
    _draw(a, prim_path, pieces_of(spec), _steel(a), a.mat("part", *FRICTION), patch=PAD_PATCH)
    # Two parts joined by a pin or a thread run through each other (the bolt through its lug, the nut round the bolt):
    # they never collide with each other, joined or not.
    other = getattr(spec, "held", "") or getattr(spec, "swing", "") or getattr(spec, "bolt", "")
    if other:
        UsdPhysics.FilteredPairsAPI.Apply(a.root).CreateFilteredPairsRel().AddTarget(prim_path.rsplit("/", 1)[0] + "/" + other)
    return a.root


# -- joints ------------------------------------------------------------------------------------------------------------

def _joints() -> list:
    """Every joint the parts in the scene need: (name, kind, first part, second part)."""
    out = []
    for n, s in _SPECS.items():
        if n not in _PATHS:
            continue
        if isinstance(s, Half) and s.which == "swing" and s.held in _PATHS:
            out.append((f"{n}_hinge", "hinge", s.held, n))
        elif isinstance(s, Bolt) and s.swing in _PATHS:
            out.append((f"{n}_pivot", "pivot", s.swing, n))
        elif isinstance(s, Nut) and s.bolt in _PATHS:
            out.append((f"{n}_thread", "thread", s.bolt, n))
    return out


def _joint_path(j) -> str:
    return f"{_PATHS[j[2]]}/{j[0]}"


def _start_angle(j) -> float:
    """A hinge's opening or a pivot's swing out as the parts are first put down (degrees)."""
    q0, q1 = _SPECS[j[2]].quat, _SPECS[j[3]].quat
    return swing_open(q0, q1) if j[1] == "hinge" else (bolt_out(q0, q1) if j[1] == "pivot" else 0.0)


def _author(j) -> None:
    """Author one joint: disabled first, its frames set, enabled last."""
    from isaaclab.sim.utils.stage import get_current_stage
    from pxr import Gf, PhysxSchema, UsdPhysics

    name, kind, first, second = j
    stage = get_current_stage()
    path = _joint_path(j)
    pos0, pos1, rot0 = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), Gf.Quatf(1.0)
    if kind == "hinge":                    # the swing half turns about the pin; the joint's angle is minus the opening
        jt = UsdPhysics.RevoluteJoint.Define(stage, path)
        jt.CreateJointEnabledAttr().Set(False)
        jt.CreateAxisAttr().Set("Z")
        pos0 = pos1 = (HINGE_R, 0.0, 0.0)
        jt.CreateLowerLimitAttr().Set(float(-SWING_RANGE[1]))
        jt.CreateUpperLimitAttr().Set(float(-SWING_RANGE[0]))
    elif kind == "pivot":                  # the bolt turns about its pin; the joint's angle is minus its swing out
        jt = UsdPhysics.RevoluteJoint.Define(stage, path)
        jt.CreateJointEnabledAttr().Set(False)
        jt.CreateAxisAttr().Set("Z")
        pos0 = (PIVOT[0], PIVOT[1], 0.0)
        rot0 = Gf.Quatf(math.cos(-math.pi / 4), 0.0, 0.0, math.sin(-math.pi / 4))
        jt.CreateLowerLimitAttr().Set(float(-BOLT_RANGE[1]))
        jt.CreateUpperLimitAttr().Set(float(-BOLT_RANGE[0]))
    else:                                  # the thread: a plain joint, every axis locked but the turn and the slide along x
        jt = UsdPhysics.Joint.Define(stage, path)
        jt.CreateJointEnabledAttr().Set(False)
    jt.CreateBody0Rel().SetTargets([_PATHS[first]])
    jt.CreateBody1Rel().SetTargets([_PATHS[second]])
    jt.CreateLocalPos0Attr().Set(Gf.Vec3f(*(float(v) for v in pos0)))
    jt.CreateLocalRot0Attr().Set(rot0)
    jt.CreateLocalPos1Attr().Set(Gf.Vec3f(*(float(v) for v in pos1)))
    jt.CreateLocalRot1Attr().Set(Gf.Quatf(1.0))
    jt.CreateExcludeFromArticulationAttr().Set(True)
    jt.CreateCollisionEnabledAttr().Set(False)
    prim = jt.GetPrim()
    if kind in ("hinge", "pivot"):
        # Pin friction: a spring toward where the pin last slipped to (see _follow), which holds the part up to the
        # drag and no further. (A damping-only drive did not hold: the parts crept under their own weight.)
        stiff = (HINGE_DRAG if kind == "hinge" else PIVOT_DRAG) / SLIP
        drive = UsdPhysics.DriveAPI.Apply(prim, "angular")
        drive.CreateTypeAttr().Set("force")
        drive.CreateStiffnessAttr().Set(float(stiff))
        drive.CreateDampingAttr().Set(float(stiff) * 0.05)
        drive.CreateTargetPositionAttr().Set(float(-_start_angle(j)))
        drive.CreateMaxForceAttr().Set(1.0e3)
    else:
        for dof in ("transY", "transZ", "rotY", "rotZ"):
            limit = UsdPhysics.LimitAPI.Apply(prim, dof)          # low > high: locked
            limit.CreateLowAttr(1.0)
            limit.CreateHighAttr(-1.0)
        limit = UsdPhysics.LimitAPI.Apply(prim, "transX")
        limit.CreateLowAttr(float(S_RANGE[0]))
        limit.CreateHighAttr(float(S_RANGE[1]))
        turn = UsdPhysics.DriveAPI.Apply(prim, "rotX")            # thread friction (per degree a second)
        turn.CreateTypeAttr().Set("force")
        turn.CreateStiffnessAttr().Set(0.0)
        turn.CreateDampingAttr().Set(float(THREAD_DRAG) * math.pi / 180.0)
        turn.CreateTargetVelocityAttr().Set(0.0)
        turn.CreateMaxForceAttr().Set(1.0e6)
        slide = UsdPhysics.DriveAPI.Apply(prim, "transX")         # the thread's draw along the bolt
        slide.CreateTypeAttr().Set("force")
        slide.CreateStiffnessAttr().Set(float(THREAD_K))
        slide.CreateDampingAttr().Set(float(THREAD_DAMP))
        slide.CreateTargetPositionAttr().Set(float(S_START))
        slide.CreateMaxForceAttr().Set(float(THREAD_PULL))
    PhysxSchema.PhysxJointAPI.Apply(prim)
    jt.CreateJointEnabledAttr().Set(True)       # last write, after the frames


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


_SPAWNERS = {Outlet: _spawn_outlet, Elbow: _spawn_elbow, Gasket: _spawn_gasket, Half: _spawn_loose, Bolt: _spawn_loose, Nut: _spawn_loose}
_BOUNDS: dict = {}


