

def _rx(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])


ROD_AT = np.array([-ROD_OFF, 0.0, 0.0])                       # in the fixture's frame
PIN_AT_ROD = np.array([0.0, -HUB_R, Z_H])                     # the handle's pin in the rod's frame
KEEP_AT = np.array([-ROD_OFF, -HASP_AT, Z_H + KEEP_UP])       # the keeper's pin in the fixture's frame


def rod_pose(door_pos, theta_deg: float = 0.0) -> tuple:
    """The rod's position and quaternion when it stands ``theta_deg`` from locked."""
    return np.asarray(door_pos, float) + ROD_AT, turn_z(-math.radians(theta_deg))


def handle_pose(door_pos, theta_deg: float = 0.0, lift_deg: float = 0.0) -> tuple:
    """The handle's position (its pin) and quaternion."""
    rz = _rz(-math.radians(theta_deg))
    return np.asarray(door_pos, float) + ROD_AT + rz @ PIN_AT_ROD, _quat(rz @ _rx(-math.radians(lift_deg)))


def keeper_pose(door_pos, flip_deg: float = 0.0) -> tuple:
    """The keeper's position (its pin) and quaternion when it is flipped ``flip_deg`` up from hanging."""
    return np.asarray(door_pos, float) + KEEP_AT, _quat(_rx(math.radians(flip_deg)))


def angles(rod_quat, handle_quat, keeper_quat) -> tuple:
    """(theta, lift, flip) in degrees from the three parts' quaternions (the fixture square to the world)."""
    r, h, k = _rotation(rod_quat), _rotation(handle_quat), _rotation(keeper_quat)
    theta = -math.degrees(math.atan2(r[1, 0], r[0, 0]))
    rel = r.T @ h
    lift = -math.degrees(math.atan2(rel[2, 1], rel[1, 1]))
    flip = math.degrees(math.atan2(k[2, 1], k[1, 1]))
    if flip < -90.0:
        flip += 360.0
    return theta, lift, flip


def grip_pose(door_pos, theta_deg: float, lift_deg: float, lever: float) -> tuple:
    """A point on the handle's centre line ``lever`` out from the pipe's axis (measured along the handle), with the
    direction into the door's face there (level), the handle's own up, and the direction along the handle to its tip."""
    pos, quat = handle_pose(door_pos, theta_deg, lift_deg)
    rot = _rotation(quat)
    return pos + rot @ np.array([0.0, -(lever - HUB_R), 0.0]), rot[:, 0], rot[:, 2], -rot[:, 1]


def seat_gap(theta_deg: float) -> float:
    """How far the bar's door-side face is from the hasp's face, at the hasp's middle (m)."""
    return HASP_AT * math.sin(math.radians(theta_deg))


def seat_rise(lift_deg: float) -> float:
    """How far the bar's underside is above the seat, at the hasp's middle (m)."""
    return (HASP_AT - HUB_R) * math.sin(math.radians(lift_deg)) + (Z_H - BAR_H / 2 - SEAT_Z)


def segment_distance(points, a, b) -> float:
    """The smallest distance from any of ``points`` to the segment a-b."""
    p, a, b = np.atleast_2d(np.asarray(points, float)), np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip((p - a) @ ab / max(float(ab @ ab), 1e-12), 0.0, 1.0)
    return float(np.linalg.norm(p - (a + t[:, None] * ab), axis=1).min())

