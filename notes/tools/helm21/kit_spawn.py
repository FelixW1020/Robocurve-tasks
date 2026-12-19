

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
