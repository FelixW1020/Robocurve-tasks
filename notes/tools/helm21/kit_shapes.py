

def _rz(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _slab(lo, hi) -> np.ndarray:
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)


def head_ring(z: float, hw: float, xf: float, xb: float, n: int = N_HEAD) -> np.ndarray:
    """One oval section of the head in the Head's frame (the face looks along -x)."""
    cx, a = (xf + xb) / 2, (xf - xb) / 2
    t = 2 * math.pi * (np.arange(n) + 0.5) / n
    return np.column_stack([-(cx + a * np.cos(t)), hw * np.sin(t), np.full(n, RISE + z)])


def head_pieces() -> list:
    """The block and the head: (points, colour) convex pieces in the Head's frame."""
    out = [(_slab((-BLOCK[0] / 2, -BLOCK[1] / 2, 0.0), (BLOCK[0] / 2, BLOCK[1] / 2, RISE)), WOODC)]
    for lo, hi in zip(HEAD[:-1], HEAD[1:]):
        out.append((np.vstack([head_ring(*lo), head_ring(*hi)]), FOAM))
    return out


def post_pieces() -> list:
    return [(_slab((-POST[0] / 2, -POST[1] / 2, 0.0), (POST[0] / 2, POST[1] / 2, POST[2])), WOODC)]


def on_post(post_pos) -> tuple:
    """The helmet's pose resting on the stand: its liner on the post's four top corners."""
    drop = C_IN * math.sqrt(max(0.0, 1.0 - (POST[0] / 2 / A_IN) ** 2 - (POST[1] / 2 / B_IN) ** 2))
    return np.asarray(post_pos, float) + np.array([0.0, 0.0, POST[2] - drop + 0.001]), (0.0, 0.0, 0.0, 1.0)


def helmet_points() -> np.ndarray:
    """Points over the helmet's shell (Helmet's frame), for distance checks."""
    return np.vstack([pts for _, _, pts in helmet_cells()])


def twist_between(q0, q1, start=None) -> float:
    """Degrees of twist about its own length between two neighbouring pieces of a strap (or its holder and the first
    piece, with ``start`` the piece's starting rotation in the holder's frame)."""
    r0 = _rotation(q0) if start is None else _rotation(q0) @ np.asarray(start, float)
    rel = r0.T @ _rotation(q1)
    x, y, z, w = _quat(rel)
    return math.degrees(2.0 * math.atan2(x, w if abs(w) > 1e-9 else 1e-9)) if w >= 0 else math.degrees(2.0 * math.atan2(-x, -w))


def head_points(n: int = 24) -> np.ndarray:
    """Points over the head's surface (Head's frame), for distance checks."""
    return np.vstack([head_ring(*s, n=n) for s in HEAD])


def chin_point() -> np.ndarray:
    """The underside of the chin's point, in the Head's frame."""
    return np.array([-CHIN[0], 0.0, RISE + CHIN[1]])


def brow_front() -> np.ndarray:
    """The middle of the brow line at the front of the head, in the Head's frame."""
    lo, hi = HEAD[5], HEAD[6]
    f = (BROW - lo[0]) / (hi[0] - lo[0])
    return np.array([-(lo[2] + f * (hi[2] - lo[2])), 0.0, RISE + BROW])


def _dome(a: float, b: float, c: float, el: float, az: float) -> np.ndarray:
    """A point of a half-ellipsoid dome: azimuth from the helmet's front (-x) round to its left (+y), elevation up."""
    e, t = math.radians(el), az
    return np.array([-a * math.cos(e) * math.cos(t), b * math.cos(e) * math.sin(t), c * math.sin(e)])


def helmet_cells() -> list:
    """(band, segment, points) for every solid cell of the helmet's dome, in the Helmet's frame."""
    out = []
    step = 2 * math.pi / N_AZ
    for bi, (e0, e1) in enumerate(zip(BANDS[:-1], BANDS[1:])):
        for k in range(N_AZ):
            if (bi, k) in VENTS:
                continue
            az0, az1 = (k - 0.5) * step, (k + 0.5) * step
            pts = [_dome(*dims, e, az) for dims in ((A_OUT, B_OUT, C_OUT), (A_IN, B_IN, C_IN)) for e in (e0, e1) for az in (az0, az1)]
            out.append((bi, k, np.array(pts)))
    return out


def helmet_pieces() -> list:
    """The helmet: shell-and-liner cells, the fit band inside its rim, and the two stiff strap Ys."""
    out = [(pts, SHELL) for _, _, pts in helmet_cells()]
    # the fit band: a ring of pads 4 mm proud of the liner just above the rim plane, leaving the head 2 to 3 mm
    step = 2 * math.pi / N_AZ
    for k in range(N_AZ):
        az0, az1 = (k - 0.5) * step, (k + 0.5) * step
        pts = [_dome(a, b, C_IN, e, az) for (a, b) in ((A_IN, B_IN), (A_IN - 0.004, B_IN - 0.0025)) for e in (0.0, 9.0) for az in (az0, az1)]
        out.append((np.array(pts), LINERC))
    for s in (-1.0, 1.0):                       # the Y of the side straps: a thin stiff tab down to the divider
        d = np.array([DIVIDER[0], s * DIVIDER[1], DIVIDER[2]])
        out.append((_slab((d[0] - 0.012, d[1] - 0.001, d[2]), (d[0] + 0.012, d[1] + 0.001, 0.004)), WEB))
    return out


def divider(side: float) -> np.ndarray:
    """A strap divider (where the chin strap starts) in the Helmet's frame; ``side`` +1 is the helmet's left (+y)."""
    return np.array([DIVIDER[0], side * DIVIDER[1], DIVIDER[2]])


def seated_pose(head_pos) -> tuple:
    """Where the helmet's origin is when it sits level on the head, facing forward."""
    return np.asarray(head_pos, float) + np.array([-HELMET_C, 0.0, RISE + RIM_UP]), (0.0, 0.0, 0.0, 1.0)


def socket_pieces() -> list:
    """The socket half in its own frame (x toward the plug; its mouth is at x = +SOCKET[0]/2). The mouth's inner edges
    are bevelled by FLARE over the last FLARE_IN, as moulded sockets are."""
    L, W, T = SOCKET
    m = L / 2
    out = [(_slab((-m, -W / 2, -CAV_T / 2), (m - CAV_D, W / 2, CAV_T / 2)), BUCKLE)]
    for s in (-1.0, 1.0):                                   # top and bottom plates
        pts = [(x, y, s * z) for y in (-W / 2, W / 2) for (x, z) in ((-m, CAV_T / 2), (-m, T / 2), (m, T / 2), (m, CAV_T / 2 + FLARE), (m - FLARE_IN, CAV_T / 2))]
        out.append((np.array(pts), BUCKLE))
    for s in (-1.0, 1.0):
        front = [(x, s * y, z) for z in (-CAV_T / 2 - FLARE, CAV_T / 2 + FLARE) for (x, y) in ((m - WIN[0], CAV_W / 2), (m - WIN[0], W / 2), (m, W / 2), (m, CAV_W / 2 + FLARE), (m - FLARE_IN, CAV_W / 2))]
        out.append((np.array(front), BUCKLE))               # front of the side wall
        y0, y1 = sorted((s * CAV_W / 2, s * W / 2))
        out.append((_slab((m - CAV_D, y0, -CAV_T / 2), (m - WIN[1], y1, CAV_T / 2)), BUCKLE))  # behind the window
    return out


def plug_pieces() -> list:
    """The plug's body and middle guide in its own frame (x toward the socket; the body's front face at x = +PLUG_BODY[0]/2)."""
    L, W, T = PLUG_BODY
    f = L / 2
    tl, tw, tt = TONGUE
    tip = np.array([[f + tl, y, z] for y in (-tw / 2 + 0.0008, tw / 2 - 0.0008) for z in (-0.0010, 0.0010)])
    root = np.array([[x, y, z] for x in (f, f + tl - 0.004) for y in (-tw / 2, tw / 2) for z in (-tt / 2, tt / 2)])
    return [(_slab((-f, -W / 2, -T / 2), (f, W / 2, T / 2)), BUCKLE), (np.vstack([root, tip]), BUCKLE)]


def prong_pieces(side: float) -> list:
    """One prong in its own frame: its origin is on the plug's front face at the prong's middle line; x toward the
    socket; ``side`` +1 is the prong on the plug's +y side (its barb points to +y)."""
    pl, pw, pt = PRONG
    bar = np.array([[x, y, z] for x in (0.0, pl - 0.005) for y in (-pw / 2, pw / 2) for z in (-pt / 2, pt / 2)])
    tip = np.array([[pl, y, z] for y in (-pw / 2, side * (pw / 2 - 0.0016)) for z in (-0.0010, 0.0010)])
    o = side * pw / 2                                   # the outer face
    b0, b1 = BARB_FROM, BARB_FROM + BARB_LEN            # the barb: square at the back, ramped at the front
    barb = np.array([[x, y, z] for (x, y) in ((b0, o - side * 0.0005), (b0, o + side * BARB), (b1, o + side * BARB), (b1 + BARB_RAMP, o), (b1 + BARB_RAMP, o - side * 0.0005))
                     for z in (-pt / 2, pt / 2)])
    return [(np.vstack([bar, tip]), BUCKLE), (barb, BUCKLE)]


def prong_origin(side: float) -> np.ndarray:
    """A prong's origin in the plug's frame, at rest."""
    return np.array([PLUG_BODY[0] / 2, side * PRONG_Y, 0.0])


def strap_end(kind: str) -> np.ndarray:
    """Where the strap is fixed, in a half's frame."""
    L = SOCKET[0] if kind == "socket" else PLUG_BODY[0]
    return np.array([-L / 2 + BAR, 0.0, 0.0])


def hang_frame() -> np.ndarray:
    """A strap piece's (and a buckle half's) rotation when it hangs straight down beside the head: x down, y along
    the head (toward its back), z through the webbing."""
    return np.column_stack([(0.0, 0.0, -1.0), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0)])


def strap_start(anchor) -> tuple:
    """Start poses for one side's strap hanging straight down from ``anchor`` (world): the links' (pos, quat), then
    the half's pose for each kind."""
    a = np.asarray(anchor, float)
    q = _quat(hang_frame())
    links = [(a + np.array([0.0, 0.0, -(k + 0.5) * PITCH]), q) for k in range(LINKS)]
    end = a + np.array([0.0, 0.0, -LINKS * PITCH])
    halves = {kind: (end + np.array([0.0, 0.0, float(strap_end(kind)[0])]), q) for kind in ("socket", "plug")}
    return links, halves


def strap_on_table(anchor, side: float, table_z: float) -> tuple:
    """As ``strap_start``, for a strap longer than its anchor is high: it hangs to the table and the rest lies on the
    table, running away from the stand (toward +y for ``side`` +1). ``table_z`` is the table top (world)."""
    a = np.asarray(anchor, float)
    down = hang_frame()
    flat = np.column_stack([(0.0, side, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, -side)])
    lie = table_z + 0.0055                                   # a lying piece's middle above the table
    n_down = int((a[2] - lie) // PITCH)                      # whole pieces that hang
    corner = a + np.array([0.0, 0.0, -n_down * PITCH])
    links, out = [], np.array([0.0, side, 0.0])
    for k in range(LINKS):
        if k < n_down:
            links.append((a + np.array([0.0, 0.0, -(k + 0.5) * PITCH]), _quat(down)))
        elif k == n_down:                                    # the piece that reaches the table, slanting
            drop = corner[2] - lie
            run = math.sqrt(max(1e-9, PITCH ** 2 - drop ** 2))
            x = np.array([0.0, side * run, -drop]) / PITCH
            rot = np.column_stack([x, (1.0, 0.0, 0.0), np.cross(x, (1.0, 0.0, 0.0))])
            links.append((corner + x * PITCH / 2, _quat(rot)))
            last = corner + x * PITCH
        else:
            links.append((last + out * PITCH / 2, _quat(flat)))
            last = last + out * PITCH
    halves = {kind: (last - flat @ strap_end(kind), _quat(flat)) for kind in ("socket", "plug")}
    return links, halves


def mate_state(plug_pos, plug_quat, socket_pos, socket_quat) -> dict:
    """How the plug sits in the socket: ``depth`` (m) of the plug's front face past the socket's mouth (0 when mated,
    negative while still out), ``off`` (m) sideways and through the thickness, ``lean`` (deg) between their axes."""
    rs, rp = _rotation(socket_quat), _rotation(plug_quat)
    face = to_local(place(plug_pos, plug_quat, (PLUG_BODY[0] / 2, 0.0, 0.0)), socket_pos, socket_quat)
    lean = math.degrees(math.acos(max(-1.0, min(1.0, float(-(rs[:, 0] @ rp[:, 0]))))))
    return {"depth": float(SOCKET[0] / 2 - face[0]), "off": float(math.hypot(face[1], face[2])), "lean": lean}


def latched(plug_pos, plug_quat, socket_pos, socket_quat, prong_out: tuple) -> bool:
    """The buckle is fastened: the plug home in the socket within 1.5 mm, in line within 8 degrees, and both prongs
    sprung back out to within 0.5 mm of their rest places (their barbs in the socket's windows)."""
    m = mate_state(plug_pos, plug_quat, socket_pos, socket_quat)
    return bool(abs(m["depth"]) <= 0.0015 and m["off"] <= 0.0015 and m["lean"] <= 8.0 and all(abs(p) <= 0.0005 for p in prong_out))


def prong_pressed(prong_pos, plug_pos, plug_quat, side: float) -> float:
    """How far (m) a prong is pressed in from its rest place."""
    loc = to_local(prong_pos, plug_pos, plug_quat)
    return float(side * (side * PRONG_Y - loc[1]))


def helmet_fit(helmet_pos, helmet_quat, head_pos) -> dict:
    """Where the helmet is on the head: ``rim`` (m) of the front rim above the brow line, ``tilt`` (deg) of its rim
    plane from level, ``yaw`` (deg) of its front from the head's front, ``off`` (m) of its middle from where it sits."""
    r = _rotation(helmet_quat)
    front = place(helmet_pos, helmet_quat, (-A_OUT, 0.0, 0.0))
    brow = np.asarray(head_pos, float) + brow_front()
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, float(r[2, 2])))))
    fwd = -r[:, 0]
    yaw = math.degrees(math.atan2(float(fwd[1]), float(-fwd[0])))
    seat, _ = seated_pose(head_pos)
    return {"rim": float(front[2] - brow[2]), "tilt": tilt, "yaw": yaw, "off": float(np.linalg.norm((np.asarray(helmet_pos, float) - seat)[:2])),
            "up": float(np.asarray(helmet_pos, float)[2] - seat[2])}
