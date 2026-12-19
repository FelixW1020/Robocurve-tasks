def need(q, what: str):
    if q is None:
        raise RuntimeError(f"out of reach: {what}")
    return q


def plan(T, mode: str = "full") -> dict:
    """The demo's fixed targets, from the task file's layout (world, m)."""
    K = T.K
    op, _ = T.outlet_pose()
    joint = op - np.array([0.0, 0.0, K.WEB / 2])                 # the middle of the made-up joint
    ep, _ = T.elbow_start()
    face = np.array([ep[0], ep[1], T.TOP + T.ELBOW_FACE])        # the elbow's upper face in the rack
    gp, _ = T.gasket_start()
    cs = T.clamp_start()
    t = math.acos(1.0 - HOLD_X / K.ELBOW_R)
    hold = K.bend_point(t)                                        # where on the elbow the left hand holds it (Elbow frame)
    seat = op - np.array([0.0, 0.0, K.WEB]) - (np.array([0.0, 0.0, E_LOW]) if mode == "low" else 0.0)
    off = np.array([G_OFF, 0.0, 0.0]) if mode == "offgasket" else np.zeros(3)
    held = np.asarray(cs[T.HELD][0], float)
    grip = np.array([0.0, -GRIP_R, 0.0])
    roll = 90.0 + math.degrees(t)                                 # the left hand's roll: its pads along the bend's slope
    tangent = np.array([math.sin(t), 0.0, -math.cos(t)])          # the tube's direction where it is held
    l_rot = level((0.0, -1.0, 0.0), roll)
    settle = np.array([E_SETTLE[0], E_SETTLE[1], 0.0])
    return {"joint": joint, "elbow_roll": roll, "elbow_rot": l_rot,
            "gasket": {"take": np.array([gp[0], gp[1], T.TOP + T.PEG_H + K.WEB / 2 + PINCH_UP]),
                       "on": face + off + np.array([0.0, 0.0, K.WEB / 2 + PINCH_UP])},
            "elbow": {"take": face + hold, "seat": seat + hold + settle,
                      "rim": seat + np.array([K.ELBOW_A - K.RIM_T / 2, 0.0, -(K.ELBOW_A + K.FLANGE_R)])},
            "clamp": {"take": held + grip, "seat": joint + grip}}


def script(T, left, right, mode: str = "full", idle_s: float = 150.0, upto: str = "nut"):
    """The demo as a generator: one yield per control step."""
    from yam_arena.constants import READY

    K = T.K
    if mode == "still":
        yield from wait(idle_s)
        return
    p = plan(T, mode)
    ready = np.array(READY, float)
    joint = p["joint"]
    X, Y = np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0])
    r_down, l_rot = down(0.0), p["elbow_rot"]
    r_left, r_side, r_fwd = level(Y), level(Y, 90.0), level(X)

    # 1. The gasket: off its peg by its rim, onto the elbow's upper face.
    if mode != "nogasket":
        g = p["gasket"]
        high = g["on"][2] + G_OVER
        up0, up1 = np.array([g["take"][0], g["take"][1], high]), np.array([g["on"][0], g["on"][1], high])
        yield from right.move_joints(need(reach(right, up0, r_down), "above the gasket"), 2.5, grip=gap(G_OPEN))
        rs = Sag(right)
        yield from glide(rs, g["take"], 2.0, r_down)
        yield from glide(rs, g["take"], 0.4, r_down)
        yield from right.set_grip(gap(G_HOLD), 0.6)
        yield from wait(0.3)
        yield from glide(rs, up0, 1.5, r_down)
        yield from glide(rs, up1, 2.0, r_down)
        yield from glide(rs, up1, 0.4, r_down)
        yield from glide(rs, g["on"] + G_DROP * UP, 2.0, r_down)
        yield from glide(rs, g["on"] + G_DROP * UP, 0.4, r_down)
        yield from right.set_grip(gap(G_OPEN), 0.5)
        yield from wait(0.3)
        yield from glide(rs, up1, 1.2, r_down)
    yield from right.move_joints(ready, 2.0, grip=gap(C_OPEN))
    if upto == "gasket":
        return

    # 2. The elbow: the left hand takes its level leg, lifts it out of the rack, carries it under the outlet and
    #    raises it until the gasket meets the outlet's face.
    e = p["elbow"]
    take, seat = e["take"], e["seat"]
    yield from left.move_joints(need(reach(left, take - E_LEAD * l_rot[:, 2], l_rot), "beside the elbow"), 3.0, grip=gap(E_OPEN))
    ls = Sag(left)
    yield from glide(ls, take, 2.0, l_rot)
    yield from glide(ls, take, 0.4, l_rot)
    yield from left.set_grip(gap(E_HOLD), 0.6)
    yield from wait(0.3)
    yield from glide(ls, take + E_FREE * UP, 1.5, l_rot)
    yield from glide(ls, take + E_FREE * UP, 1.0, l_rot)       # until the hand has taken up the elbow's weight
    yield from glide(ls, take + E_FREE * UP + E_ASIDE * X, 1.2, l_rot)
    under = seat - E_UNDER * UP                       # it travels low, so that the wrist passes under the outlet
    yield from glide(ls, np.array([under[0], under[1], take[2] + E_FREE]), 3.5, l_rot)
    yield from glide(ls, under, 2.0, l_rot)
    yield from glide(ls, under, 0.5, l_rot)
    yield from glide(ls, seat, 2.0, l_rot)
    ls.frozen = True                                  # from here the hand pushes up: its error is the push
    yield from glide(ls, seat + E_PUSH * UP, 0.6, l_rot)
    if mode == "nohold":
        yield from left.set_grip(gap(E_OPEN), 0.5)
        ls.frozen = False
        yield from glide(ls, seat - E_LEAD * l_rot[:, 2], 1.5, l_rot)
        yield from left.move_joints(ready, 2.0)
    if upto == "elbow":
        yield from wait(2.0)
        return

    # 3. The clamp: the right hand slides onto the held half's ring from the robot's side, lifts the clamp level with
    #    the joint, brings it to the joint's right and slides that half onto the two flanges.
    c = p["clamp"]
    c_take, c_seat = c["take"], c["seat"]
    yield from right.move_joints(need(reach(right, c_take - C_LEAD * X, r_left), "beside the clamp"), 3.0, grip=gap(C_OPEN))
    rs = Sag(right)
    yield from glide(rs, c_take, 1.8, r_left)
    yield from glide(rs, c_take, 0.4, r_left)
    yield from right.set_grip(gap(C_HOLD), 0.6)
    yield from wait(0.3)
    lifted = np.array([c_take[0], c_take[1], c_seat[2]])
    pre = c_seat - PRE * Y
    yield from glide(rs, lifted, 2.5, r_left)
    yield from glide(rs, lifted, 0.8, r_left)
    yield from glide(rs, np.array([pre[0], c_take[1], pre[2]]), 3.0, r_left)
    yield from glide(rs, pre, 0.8, r_left)
    yield from glide(rs, pre, 0.5, r_left)
    yield from glide(rs, c_seat, 3.0, r_left)
    rs.frozen = True
    yield from glide(rs, c_seat + C_PUSH * Y, 0.5, r_left)
    # The right hand keeps hold of the half it has put on, which now carries the elbow, while the left hand lets go of
    # the bend (its palm stands only 11 mm below the clamp, in the other half's way) ...
    if mode != "nohold":
        ls.frozen = False                             # the elbow's weight leaves the hand as it opens: let it settle
        yield from glide(ls, seat, 0.8, l_rot)
        yield from together(left.set_grip(gap(E_OPEN), 1.0), glide(ls, seat, 1.4, l_rot))
        yield from glide(ls, seat - E_DOWN * UP, 0.8, l_rot)
        out = seat - E_DOWN * UP - E_OUT * l_rot[:, 2]
        yield from glide(ls, out, 1.5, l_rot)
        # ... and props the elbow up from underneath: its shut fingers under the rim of the elbow's lower flange
        l_flat = level(-Y, 180.0)
        rim = e["rim"]                                # the lowest point of that rim, with the elbow on the joint
        low = np.array([rim[0], out[1], rim[2] - FINGER_HALF - PROP_UNDER])
        yield from together(glide(ls, np.array([out[0], out[1], low[2]]), 1.5, l_flat, rot_from=l_rot), left.set_grip(0.0, 1.0))
        yield from glide(ls, low, 1.0, l_flat)
        yield from glide(ls, np.array([rim[0], rim[1], low[2]]), 1.5, l_flat)
        yield from glide(ls, rim - FINGER_HALF * UP, 1.2, l_flat)
        ls.frozen = True
        yield from glide(ls, rim + (PROP_PUSH - FINGER_HALF) * UP, 0.8, l_flat)
    # ... then the right hand lets go of the clamp.
    rs.frozen = False                                 # the clamp's weight leaves the hand as it opens: let it settle
    yield from together(right.set_grip(gap(C_OPEN), 0.8), glide(rs, c_seat + C_PUSH * Y, 1.0, r_left))
    back = joint - C_BACK * Y
    yield from glide(rs, back, 1.5, r_left)
    if upto == "seat":
        yield from wait(2.0)
        return

    # 4. Fingers shut and side by side, round the back of the joint, and the swing half swept toward the robot.
    yield from together(glide(rs, back, 1.5, r_side, rot_from=r_left), right.set_grip(0.0, 1.0))
    yield from glide(rs, back + BEHIND * X, 2.0, r_side)
    yield from glide(rs, joint + BEHIND * X + SW_Y * Y, 2.0, r_side)
    yield from glide(rs, joint + BEHIND * X + SW_Y * Y, 0.4, r_side)
    yield from glide(rs, joint + SW_END * X + SW_Y * Y, 4.0, r_side)
    yield from glide(rs, joint + SW_END * X + SW_Y * Y, 0.6, r_side)
    yield from glide(rs, joint + BEHIND * X + SW_Y * Y, 1.5, r_side)
    yield from glide(rs, back + BEHIND * X, 2.0, r_side)
    turn = joint + TURN_AT[0] * X + TURN_AT[1] * Y
    yield from glide(rs, turn, 2.5, r_side)
    if upto == "sweep":
        yield from wait(2.0)
        return

    # 5. The wing nut, end on, by the tips of its wings (they lie level): the hand stays in line with the bolt, draws
    #    the swing half shut with the bolt held out past the other lug, then swings the bolt into the slot.
    def on_nut(open_deg, out_deg, along, roll):
        """The hand's place and rotation on the nut: in line with the bolt, the pads on the wings' tips."""
        bp, bq = K.bolt_pose(*K.swing_pose(joint, (0.0, 0.0, 0.0, 1.0), open_deg), out_deg)
        along_bolt = K._rotation(bq)[:, 0]
        return np.asarray(bp, float) + along_bolt * (along + K.WING_AT + TIP_BACK), level(-along_bolt, roll)

    out_at = lambda open_deg: max(0.0, min(OUT_HIGH, POINT_MAX - open_deg))   # noqa: E731
    s = K.S_START
    w0, w_rot = on_nut(SWEPT, T.OUT0, s, 90.0)
    lead = -NUT_LEAD * w_rot[:, 2]
    yield from together(glide(rs, turn, 2.0, w_rot, rot_from=r_side), right.set_grip(gap(W_OPEN), 1.0))
    yield from glide(rs, w0 + lead, 2.5, w_rot)
    yield from glide(rs, w0, 1.5, w_rot)
    yield from glide(rs, w0, 0.4, w_rot)
    yield from right.set_grip(gap(W_HOLD), 0.6)
    yield from wait(0.3)
    rs.frozen = True
    n = round(1.5 * CONTROL_HZ)
    for k in range(1, n + 1):                         # the bolt swung further out first, where the swing half stands
        rs.to(*on_nut(SWEPT, T.OUT0 + (out_at(SWEPT) - T.OUT0) * k / n, s, 90.0))
        yield
    n = round(4.0 * CONTROL_HZ)
    for k in range(1, n + 1):
        open_deg = SWEPT * (1.0 - k / n)
        rs.to(*on_nut(open_deg, out_at(open_deg), s, 90.0))
        yield
    yield from wait(0.3)
    n = round(3.5 * CONTROL_HZ)
    for k in range(1, n + 1):
        rs.to(*on_nut(0.0, out_at(0.0) * (1.0 - k / n), s, 90.0))
        yield
    yield from wait(0.4)

    # 6. The wing nut turned: a quarter turn in the same hold, then half a turn at a time.
    roll, bites = 90.0, ([] if mode == "loose" or upto == "bolt" else [90.0] + [BITE_DEG] * BITES)
    for bite in bites:
        if roll == 0.0:
            yield from right.set_grip(gap(W_HOLD), 0.5)
            yield from wait(0.2)
            rs.frozen = True
        n = round(bite / TURN_RATE * CONTROL_HZ)
        s1 = max(K.SEAT_S, s - K.PITCH * bite / 360.0)
        for k in range(1, n + 1):
            rs.to(*on_nut(0.0, 0.0, s + (s1 - s) * k / n, roll + bite * k / n))
            yield
        s, roll = s1, roll + bite
        yield from wait(0.2)
        yield from right.set_grip(gap(N_OPEN), 0.5)
        yield from wait(0.2)
        rs.frozen = False
        n = round(roll / TURN_RATE * CONTROL_HZ)
        for k in range(1, n + 1):                      # back round the wings with the fingers apart
            rs.to(*on_nut(0.0, 0.0, s, roll * (1.0 - k / n)))
            yield
        roll = 0.0
    if not bites:
        yield from right.set_grip(gap(N_OPEN), 0.5)
        yield from wait(0.2)
        rs.frozen = False
    end, end_rot = on_nut(0.0, 0.0, s, roll)
    yield from glide(rs, end - W_LEAD * end_rot[:, 2], 1.2, end_rot)
    if upto == "bolt":
        yield from wait(2.0)
        return
    yield from right.move_joints(ready, 2.5)
    if mode != "nohold":
        ls.frozen = False
        ls.want = None
        yield from glide(ls, np.array([rim[0], rim[1], low[2]]), 1.2, l_flat)
        yield from glide(ls, low, 1.5, l_flat)
        yield from left.move_joints(ready, 3.0)
    yield from wait(1.0)


