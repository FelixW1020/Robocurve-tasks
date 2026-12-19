class _Part(Box):
    def _check(self) -> None:
        if not self.name.isidentifier():
            raise ValueError(f"object name {self.name!r} must be a Python identifier")


@dataclass(frozen=True)
class Chair(_Part):
    """The wheelchair, fixed. ``pos``: on the floor under the middle of the seat's front edge."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = 15.0


@dataclass(frozen=True)
class Manikin(_Part):
    """The seated body, fixed. ``pos``: midway between its knees."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = 10.0


@dataclass(frozen=True)
class Leg(_Part):
    """A loose lower leg. ``body`` names the :class:`Manikin` it hangs from."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = LEG_MASS
    side: float = 1.0
    body: str = "manikin"


@dataclass(frozen=True)
class Plate(_Part):
    """A footplate. ``chair`` names the :class:`Chair` it is hinged to."""
    quat: tuple = (0.0, 0.0, 0.0, 1.0)
    mass: float | None = PLATE_MASS
    side: float = 1.0
    chair: str = "chair"


@dataclass(frozen=True)
class KitState(ObjectState):
    """A kit object as the simulator has it; ``pos`` is its own origin (see each class)."""

    joints: dict = field(default_factory=dict)


# -- geometry (pure) -------------------------------------------------------------------------------------------------

def _rotation(q) -> np.ndarray:
    x, y, z, w = (float(v) for v in q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def place(pos, quat, local) -> np.ndarray:
    """A point (or points) given in a part's own frame, in the world."""
    return np.asarray(pos, float) + np.asarray(local, float) @ _rotation(quat).T


def to_local(point, pos, quat) -> np.ndarray:
    """A world point (or points) in a part's own frame."""
    return (np.asarray(point, float) - np.asarray(pos, float)) @ _rotation(quat)


def knee_lift(leg_quat, base_quat=(0.0, 0.0, 0.0, 1.0)) -> float:
    """How far a lower leg is swung forward from hanging (rad; the foot comes toward the robot as it grows)."""
    r = _rotation(base_quat).T @ _rotation(leg_quat)
    return math.atan2(float(r[0, 2]), float(r[2, 2]))


def plate_lift(plate_quat_, side: float, base_quat=(0.0, 0.0, 0.0, 1.0)) -> float:
    """How far a plate is lifted from level (rad; 0 folded down, about 1.66 folded up)."""
    r = _rotation(base_quat).T @ _rotation(plate_quat_)
    return -side * math.atan2(float(r[2, 1]), float(r[1, 1]))


def sole_point(along: float, up: float = 0.0) -> np.ndarray:
    """A point on the foot's midline, ``along`` m forward of the heel's back and ``up`` above the sole (Leg's frame)."""
    return np.array([HEEL_BACK - along, 0.0, SOLE + up])


def foot_marks(leg_pos, leg_quat, plate_pos, plate_quat_, side: float) -> dict:
    """Where the foot is over a plate, in the plate's own frame (m): ``heel`` the middle of the heel's pad and ``mid``
    the middle of the foot, both on the sole (x front to back from the plate's middle, y from the hinge line toward the
    chair's middle counted positive, z above the plate's top); ``low`` the lowest of the sole's points above the top."""
    def loc(p):
        v = to_local(place(leg_pos, leg_quat, p), plate_pos, plate_quat_)
        return np.array([v[0], -side * v[1], v[2]])
    heel, mid = loc(sole_point(HEEL_MID)), loc(sole_point(FOOT_MID))
    under = np.array([[HEEL_BACK - s, y, SOLE + b] for s, hw, b, _ in FOOT_SECTIONS for y in (-0.6 * hw, 0.0, 0.6 * hw)])
    low = float(to_local(place(leg_pos, leg_quat, under), plate_pos, plate_quat_)[:, 2].min())
    return {"heel": heel, "mid": mid, "low": low}


def over_plate(mark) -> bool:
    """Whether a point from :func:`foot_marks` lies over the plate's top."""
    return bool(abs(mark[0]) <= PLATE_D / 2 and 0.0 <= mark[1] <= PLATE_W)


_HULLS: dict = {}


def _leg_planes() -> list:
    """Each convex piece of the leg as outward planes (normals, offsets), for point-to-leg distances."""
    if "leg" not in _HULLS:
        planes = []
        for pts, _ in leg_pieces():
            ns, ds = [], []
            for f in hull_faces(pts):
                a, b, c = pts[f[0]], pts[f[1]], pts[f[2]]
                n = np.cross(b - a, c - a)
                n /= np.linalg.norm(n)
                ns.append(n)
                ds.append(float(n @ a))
            planes.append((np.array(ns), np.array(ds)))
        _HULLS["leg"] = planes
        _HULLS["leg_pts"] = np.vstack([p for p, _ in leg_pieces()])
    return _HULLS["leg"]


def _plate_samples(side: float) -> np.ndarray:
    key = ("plate", side)
    if key not in _HULLS:
        xs = np.linspace(-PLATE_D / 2, PLATE_D / 2, 9)
        ys = np.linspace(0.0, -side * PLATE_W, 9)
        _HULLS[key] = np.array([[x, y, z] for x in xs for y in ys for z in (0.0, -PLATE_T)])
    return _HULLS[key]


def leg_plate_gap(leg_pos, leg_quat, plate_pos, plate_quat_, side: float) -> float:
    """The gap between a leg and a plate (m, 0 when they touch or overlap): the smaller of the leg's surface points'
    distances to the plate's slab and of the plate's surface points' distances to the leg's convex pieces."""
    planes = _leg_planes()
    pts = to_local(place(leg_pos, leg_quat, _HULLS["leg_pts"]), plate_pos, plate_quat_)
    lo = np.array([-PLATE_D / 2, min(0.0, -side * PLATE_W), -PLATE_T])
    hi = np.array([PLATE_D / 2, max(0.0, -side * PLATE_W), 0.0])
    d1 = float(np.linalg.norm(np.maximum(0.0, np.maximum(lo - pts, pts - hi)), axis=1).min())
    q = to_local(place(plate_pos, plate_quat_, _plate_samples(side)), leg_pos, leg_quat)
    d2 = min(float(np.maximum(0.0, (q @ ns.T - ds).max(axis=1)).min()) for ns, ds in planes)
    return min(d1, d2)


def rest_lift(drop: float | None = None) -> float:
    """The lift (rad) at which a hanging leg's sole first meets a level surface ``drop`` m below the knee (default:
    the folded-down plate's top), coming down from in front: the heel lands first."""
    drop = (SEAT_H + KNEE_UP - PLATE_TOP) if drop is None else drop
    under = np.array([[HEEL_BACK - s, SOLE + b] for s, _, b, _ in FOOT_SECTIONS])
    for deg in np.arange(60.0, 0.0, -0.05):
        a = math.radians(deg)
        z = -under[:, 0] * math.sin(a) + under[:, 1] * math.cos(a)
        if float(-z.min()) >= drop:
            return a
    return 0.0


def segment_distance(p, a, b) -> float:
    p, a, b = (np.asarray(v, float) for v in (p, a, b))
    ab = b - a
    t = float(np.clip((p - a) @ ab / max(float(ab @ ab), 1e-12), 0.0, 1.0))
    return float(np.linalg.norm(p - (a + t * ab)))


def leg_distance(points, leg_pos, leg_quat) -> float:
    """The smallest distance (m, at least 0) from any of ``points`` (world) to a leg's convex pieces."""
    planes = _leg_planes()
    q = to_local(np.atleast_2d(np.asarray(points, float)), leg_pos, leg_quat)
    return min(float(np.maximum(0.0, (q @ ns.T - ds).max(axis=1)).min()) for ns, ds in planes)


def _material(sim_utils, sf, df, combine="average"):
    try:
        return sim_utils.RigidBodyMaterialCfg(static_friction=sf, dynamic_friction=df, friction_combine_mode=combine)
    except TypeError:
        return sim_utils.RigidBodyMaterialCfg(static_friction=sf, dynamic_friction=df)


