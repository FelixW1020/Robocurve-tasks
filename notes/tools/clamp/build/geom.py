# -- shapes (pure) ---------------------------------------------------------------------------------------------------------
# A part's shape is a list of pieces in its own frame: ("hull", points, look), ("bar", centre, rot, size, look) or
# ("wire", p0, p1, radius, look).

def _circle(radius: float, sides: int = 24) -> np.ndarray:
    a = 2 * math.pi * np.arange(sides) / sides
    return np.column_stack([radius * np.cos(a), radius * np.sin(a)])


def _rings(rings, axis: str = "z", sides: int = 24) -> np.ndarray:
    """Points on circles (radius, place along the axis) round the part's z or x axis."""
    out = []
    for r, h in rings:
        c = _circle(r, sides)
        out.append(np.column_stack([c, np.full(sides, h)]) if axis == "z" else np.column_stack([np.full(sides, h), c]))
    return np.vstack(out)


def flank(radius: float) -> float:
    """How far from the gasket's middle plane a flange's sloping back lies at this radius, on a made-up joint."""
    return FLANK0 + (FLANGE_R - radius) * math.tan(TAPER)


def ferrule_pieces(sign: float = 1.0) -> list:
    """A ferrule's flange, its sealing face at z = 0 and its tube on the +z side (``sign`` 1) or the -z side (-1): the
    rim and sloping back, the face inside the gasket's groove, and the face outside it."""
    out = [("hull", _rings([(FLANGE_R, sign * GROOVE_D), (FLANGE_R, sign * RIM_T), (TUBE_R, sign * NECK_Z)]), "steel"),
           ("hull", _rings([(LAND_IN, 0.0), (LAND_IN, sign * GROOVE_D)], sides=32), "steel")]
    wide = FLANGE_R - LAND_OUT
    for k in range(SEG):
        rot = _rz(2 * math.pi * (k + 0.5) / SEG)
        out.append(("bar", rot @ np.array([LAND_OUT + wide / 2, 0.0, sign * GROOVE_D / 2]), rot,
                    (wide, 2 * FLANGE_R * math.tan(math.pi / SEG), GROOVE_D), "steel"))
    return out


def outlet_pieces(drop: float, post: float) -> list:
    """The fixed outlet: its ferrule, the drop pipe, the bar and the post. ``drop``: the face's height above the
    table; ``post``: how far along x the post stands."""
    top = STUB + BAR[1]
    return ferrule_pieces(1.0) + [
        ("hull", _rings([(TUBE_R, NECK_Z), (TUBE_R, STUB)]), "steel"),
        ("bar", np.array([post / 2, 0.0, STUB + BAR[1] / 2]), np.eye(3), (post + BAR[0], BAR[0], BAR[1]), "frame"),
        ("bar", np.array([post, 0.0, (top - BAR[1] - drop) / 2]), np.eye(3), (BAR[0], BAR[0], top - BAR[1] + drop), "frame"),
        ("bar", np.array([post, 0.0, -drop + 0.004]), np.eye(3), (0.14, 0.14, 0.008), "frame")]


def bend_point(t: float) -> np.ndarray:
    """A point on the centre line of the elbow's bend, ``t`` radians round from the end that goes on the joint."""
    return np.array([ELBOW_R * (1 - math.cos(t)), 0.0, -(ELBOW_A - ELBOW_R) - ELBOW_R * math.sin(t)])


def elbow_pieces() -> list:
    out = ferrule_pieces(-1.0) + [("hull", _rings([(TUBE_R, -NECK_Z), (TUBE_R, -(ELBOW_A - ELBOW_R))]), "steel")]
    ring = _circle(TUBE_R, 16)
    def cut(t):                                  # the tube's round section at t
        radial = np.array([-math.cos(t), 0.0, -math.sin(t)])          # from the bend's centre outward
        return bend_point(t) + ring[:, :1] * radial + ring[:, 1:] * np.array([0.0, 1.0, 0.0])
    for k in range(BEND):
        out.append(("hull", np.vstack([cut(math.pi / 2 * k / BEND), cut(math.pi / 2 * (k + 1) / BEND)]), "steel"))
    z = -ELBOW_A
    for rings in ([(TUBE_R, ELBOW_R), (TUBE_R, ELBOW_A - NECK_Z)], [(TUBE_R, ELBOW_A - NECK_Z), (FLANGE_R, ELBOW_A - RIM_T), (FLANGE_R, ELBOW_A)]):
        out.append(("hull", _rings(rings, axis="x") + np.array([0.0, 0.0, z]), "steel"))
    return out


def gasket_pieces() -> list:
    out = []
    wide = GASKET_OUT - GASKET_IN
    corner = BEAD_R + BEAD_R * (1 - math.cos(math.pi / SEG)) / 2
    for k in range(SEG):
        rot = _rz(2 * math.pi * (k + 0.5) / SEG)
        out.append(("bar", rot @ np.array([GASKET_IN + wide / 2, 0.0, 0.0]), rot, (wide, 2 * GASKET_OUT * math.tan(math.pi / SEG), WEB), "rubber"))
        a0, a1 = 2 * math.pi * k / SEG, 2 * math.pi * (k + 1) / SEG
        for s in (1.0, -1.0):
            z = s * (WEB / 2 + BEAD_UP - BEAD_RHO)
            out.append(("wire", (corner * math.cos(a0), corner * math.sin(a0), z), (corner * math.cos(a1), corner * math.sin(a1), z), BEAD_RHO, "rubber"))
    return out


def half_pieces(which: str) -> list:
    """One half of the clamp's ring (``held``: the -y side, with the slotted lug; ``swing``: the +y side, with the bolt's
    lug): the band, the groove's two sloping flanks, the hinge knuckle and the lug."""
    sgn = -1.0 if which == "held" else 1.0
    out = []
    step = math.radians(ARC[1] - ARC[0]) / CL_SEG
    thick = CL_OUT - CL_ROOT
    for k in range(CL_SEG):
        a = sgn * (math.radians(ARC[0]) + (k + 0.5) * step)
        rot = _rz(a)
        out.append(("bar", rot @ np.array([CL_ROOT + thick / 2, 0.0, 0.0]), rot, (thick, 2 * CL_OUT * math.tan(step / 2), 2 * CL_HALF), "steel"))
        for s in (1.0, -1.0):
            pts = [_rz(a + e * step / 2) @ np.array([r, 0.0, s * z]) for e in (-1.0, 1.0) for r in (CL_LIP, CL_ROOT) for z in (flank(r) + GROOVE_PLAY, CL_HALF)]
            out.append(("hull", np.array(pts), "steel"))
    box = lambda x0, x1, y0, y1, z0, z1: ("bar", np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]), np.eye(3),   # noqa: E731
                                          (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), "steel")
    g = LUG_GAP / 2
    if which == "held":
        out.append(box(LUG_IN, HINGE_R + 0.004, -0.008, -0.0005, -LUG_HALF, -0.0003))
        out.append(box(-SLOT_IN, -LUG_IN, SEAT_Y, -g, -LUG_HALF, LUG_HALF))
        out.append(box(-TINE_OUT, -SLOT_IN, SEAT_Y, -g, SLOT_HALF, LUG_HALF))
        out.append(box(-TINE_OUT, -SLOT_IN, SEAT_Y, -g, -LUG_HALF, -SLOT_HALF))
    else:
        out.append(box(LUG_IN, HINGE_R + 0.004, 0.0005, 0.008, 0.0003, LUG_HALF))
        out.append(box(-LUG_OUT, -LUG_IN, g, g + LUG_T, -LUG_HALF, LUG_HALF))
    return out


def bolt_pieces() -> list:
    return [("wire", (0.004, 0.0, 0.0), (BOLT_L - BOLT_R, 0.0, 0.0), BOLT_R, "steel")]


def nut_pieces() -> list:
    out = [("hull", _rings([(NUT_R, 0.0), (NUT_R, NUT_COLLAR)], axis="x", sides=16), "steel"),
           ("hull", _rings([(NUT_NECK, NUT_COLLAR), (NUT_NECK, NUT_L)], axis="x", sides=16), "steel")]
    for s in (1.0, -1.0):
        out.append(("bar", np.array([WING_X + WING[0] / 2, 0.0, s * (WING[3] + WING[2] / 2)]), np.eye(3), (WING[0], WING[1], WING[2]), "steel"))
    return out


def piece_points(pieces) -> np.ndarray:
    """Corner points of a list of pieces (for bounds and for measuring how near a gripper is)."""
    out = []
    for p in pieces:
        if p[0] == "hull":
            out.append(np.asarray(p[1], float))
        elif p[0] == "bar":
            c, rot, size = np.asarray(p[1], float), np.asarray(p[2], float), np.asarray(p[3], float)
            out.append(np.array([c + rot @ (np.array([sx, sy, sz]) * size / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]))
        else:
            p0, p1, r = np.asarray(p[1], float), np.asarray(p[2], float), float(p[3])
            out.append(np.array([q + d for q in (p0, p1, (p0 + p1) / 2) for d in r * np.vstack([np.eye(3), -np.eye(3)])]))
    return np.vstack(out)


# -- where the parts are (pure) -----------------------------------------------------------------------------------------------
def swing_pose(held_pos, held_quat, open_deg: float) -> tuple:
    """The swing half's pose when the clamp stands open ``open_deg`` degrees about its hinge pin."""
    rot = _rotation(held_quat)
    pin = np.array([HINGE_R, 0.0, 0.0])
    turn = _rz(-math.radians(open_deg))
    return np.asarray(held_pos, float) + rot @ (pin - turn @ pin), _quat(rot @ turn)


def swing_open(held_quat, swing_quat) -> float:
    """How far the clamp stands open (degrees; 0 with the two halves' frames together)."""
    return -_yaw_about(held_quat, swing_quat)


def bolt_pose(swing_pos, swing_quat, out_deg: float) -> tuple:
    """The bolt's pose when it is swung ``out_deg`` degrees out from lying shut across the lugs (90: straight out)."""
    rot = _rotation(swing_quat)
    return (np.asarray(swing_pos, float) + rot @ np.array([PIVOT[0], PIVOT[1], 0.0]), _quat(rot @ _rz(-(math.pi / 2 + math.radians(out_deg)))))


def bolt_out(swing_quat, bolt_quat) -> float:
    """How far the bolt is swung out from lying shut (degrees)."""
    return (-90.0 - _yaw_about(swing_quat, bolt_quat) + 180.0) % 360.0 - 180.0


def nut_pose(bolt_pos, bolt_quat, along: float, turn_deg: float = 0.0) -> tuple:
    """The nut's pose with its bearing face ``along`` metres from the bolt's pivot, turned ``turn_deg`` on the bolt."""
    rot = _rotation(bolt_quat)
    return np.asarray(bolt_pos, float) + rot[:, 0] * along, _quat(rot @ _rx(math.radians(turn_deg)))


def nut_along(bolt_pos, bolt_quat, nut_pos) -> float:
    return float((np.asarray(nut_pos, float) - np.asarray(bolt_pos, float)) @ _rotation(bolt_quat)[:, 0])


def nut_turn(bolt_quat, nut_quat) -> float:
    """The nut's turn on the bolt (degrees about the bolt's x, -180..180). Tightening makes it fall."""
    rel = _rotation(bolt_quat).T @ _rotation(nut_quat)
    return math.degrees(math.atan2(rel[2, 1], rel[1, 1]))


def seat_distance(held_pos, held_quat, bolt_pos) -> float:
    """From the bolt's pivot to the face of the slotted lug the nut bears on, measured square to that face (m)."""
    return float(to_local(bolt_pos, held_pos, held_quat)[1] - SEAT_Y)


def tilt_between(quat_a, quat_b) -> float:
    """Angle between two parts' z axes (degrees)."""
    return math.degrees(math.acos(max(-1.0, min(1.0, float(_rotation(quat_a)[:, 2] @ _rotation(quat_b)[:, 2])))))


def joint_fit(outlet_pos, outlet_quat, gasket_pos, gasket_quat, elbow_pos, elbow_quat) -> dict:
    """How the joint is made up. ``gasket_off``, ``elbow_off``: the gasket's middle and the elbow's face from the
    outlet's axis (m); ``gasket_gap``: how far the gasket's flat face is from the outlet's face (m, 0 when on it);
    ``elbow_gap``: how far the two ferrules' faces are apart beyond the gasket's thickness (m, 0 with both on the
    gasket); ``gasket_tilt``, ``elbow_tilt``: degrees from the outlet's axis."""
    g = to_local(gasket_pos, outlet_pos, outlet_quat)
    e = to_local(elbow_pos, outlet_pos, outlet_quat)
    return {"gasket_off": float(np.hypot(g[0], g[1])), "gasket_gap": float(-g[2] - WEB / 2), "gasket_tilt": tilt_between(outlet_quat, gasket_quat),
            "elbow_off": float(np.hypot(e[0], e[1])), "elbow_gap": float(-e[2] - WEB), "elbow_tilt": tilt_between(outlet_quat, elbow_quat)}


def ring_fit(half_pos, half_quat, outlet_pos, outlet_quat) -> dict:
    """Where one half of the clamp sits on the joint: ``off``: its ring's middle from the outlet's axis (m); ``up``:
    its middle plane above the gasket's on a made-up joint (m); ``tilt``: degrees from the outlet's axis."""
    h = to_local(half_pos, outlet_pos, outlet_quat)
    return {"off": float(np.hypot(h[0], h[1])), "up": float(h[2] + WEB / 2), "tilt": tilt_between(outlet_quat, half_quat)}


