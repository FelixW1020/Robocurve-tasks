def _pose(environment, name: str) -> tuple:
    pose = _np(environment.unwrapped.scene[name].data.root_link_pose_w)[0]
    return pose[:3] - _origin(environment), pose[3:7]


def _disarm() -> None:
    """Switch every joint off (before a reset puts the parts back)."""
    from isaaclab.sim.utils.stage import get_current_stage

    stage = get_current_stage()
    for j in _joints():
        prim = stage.GetPrimAtPath(_joint_path(j))
        if prim and prim.IsValid():
            prim.GetAttribute("physics:jointEnabled").Set(False)


_MECH: dict = {}                       # each joint's state, followed step by step
_WARNED: list = []


def _warn(text: str) -> None:
    if text not in _WARNED:
        _WARNED.append(text)
        print(f"[clampkit] {text}", file=sys.stderr, flush=True)


def _arm(environment) -> None:
    """Join the parts as the reset left them: the swing half on the hinge pin, the bolt on its pivot, the nut on the
    bolt's thread."""
    _MECH.clear()
    for j in _joints():
        _author(j)
        _MECH[j[0]] = ({"turns": 0.0, "phi": None, "target": S_START, "along": S_START, "past": 0.0} if j[1] == "thread"
                       else {"deg": _start_angle(j), "hold": _start_angle(j)})
    _follow(environment)


def thread_step(m: dict, phi: float, along: float) -> float:
    """Follow the nut through one step (pure). ``m``: the thread's record; ``phi``: the nut's turn on the bolt now
    (degrees); ``along``: where its bearing face is along the bolt now (m). Counts the turns, and returns where the
    thread now draws the nut to: PITCH nearer the pivot for every turn tightened, but never more than PRELOAD_MAX
    turns past where the nut is held up, and never off the bolt."""
    if m["phi"] is not None:
        m["turns"] -= ((phi - m["phi"] + 180.0) % 360.0 - 180.0) / 360.0
    m["phi"] = phi
    target = S_START - PITCH * m["turns"]
    target = min(S_RANGE[1], max(target, S_RANGE[0], along - PRELOAD_MAX * PITCH))
    m["turns"] = (S_START - target) / PITCH
    m["along"], m["past"] = along, (along - target) / PITCH
    return target


def pin_step(hold: float, deg: float) -> float:
    """Pin friction (pure): where the pin's spring is anchored after this step. It stays put while the pin is within
    SLIP degrees of it, and is dragged along SLIP behind once the pin has been forced further."""
    return hold if abs(deg - hold) <= SLIP else deg - math.copysign(SLIP, deg - hold)


def _follow(environment) -> None:
    """Follow the hinge, the bolt and the thread through this step, and set the thread's draw for the next."""
    from isaaclab.sim.utils.stage import get_current_stage
    from pxr import UsdPhysics

    for j in _joints():
        name, kind, first, second = j
        m = _MECH.get(name)
        if m is None:
            continue
        try:
            p0, q0 = _pose(environment, first)
            p1, q1 = _pose(environment, second)
            if kind in ("hinge", "pivot"):
                m["deg"] = swing_open(q0, q1) if kind == "hinge" else bolt_out(q0, q1)
                hold = pin_step(m["hold"], m["deg"])
                if abs(hold - m["hold"]) > 0.02:
                    m["hold"] = hold
                    prim = get_current_stage().GetPrimAtPath(_joint_path(j))
                    UsdPhysics.DriveAPI(prim, "angular").GetTargetPositionAttr().Set(float(-hold))
            else:
                target = thread_step(m, nut_turn(q0, q1), nut_along(p0, q0, p1))
                if abs(target - m["target"]) > 1e-6:
                    m["target"] = target
                    prim = get_current_stage().GetPrimAtPath(_joint_path(j))
                    UsdPhysics.DriveAPI(prim, "transX").GetTargetPositionAttr().Set(float(target))
        except Exception as err:                     # noqa: BLE001
            _warn(f"{name}: {err!r}")


def mechanism(name: str) -> dict:
    """A joint's state as followed since the last reset. A hinge or pivot: ``deg``. The thread: ``turns`` tightened
    since the start, ``along`` (the nut's bearing face from the pivot, m), ``target`` (where the thread draws it to),
    ``past`` (turns the nut has been turned past where it is held up)."""
    return dict(_MECH.get(name, {}))


def _local_bounds(spec) -> tuple:
    if spec.name not in _BOUNDS:
        pts = piece_points(pieces_of(spec))
        _BOUNDS[spec.name] = (pts.min(0), pts.max(0))
    return _BOUNDS[spec.name]


