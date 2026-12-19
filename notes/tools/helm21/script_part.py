MODES = ("full", "probe", "still", "look", "helmet", "held", "askew", "apart", "hold")
PHI = math.radians(50.0)                 # the right hand takes the helmet by its rim this far round from its front
DIP = math.radians(20.0)                 # ... pointing toward the helmet's middle and this far down
RIM_IN, RIM_UP = 0.008, 0.013            # the hold: this far in from the shell's outside, this far above the rim plane
RIM_GAP = 0.016                          # the pads are sent to this gap on the rim band (about 25 mm thick there)
LIFT = 0.090                             # the helmet is carried with its rim plane this far above where it sits
LET_GO = 0.0                             # ... and its rim is brought this far above where it sits (below, to seat its front) before it is let go
TILT = math.radians(10.0)                # under the chin the buckle's plane leans this far down toward the neck
LEAN = math.radians(20.0)                # each hand takes its buckle half pointing this far down from the half's width
BACK = 0.060                             # a hand starts this far back from its half, along its own pointing direction
PINCH = 0.004                            # the pads are sent to this gap on a 9.5 mm buckle half
UNDER_CHIN = (-0.078, -0.018)            # the fastened buckle's middle: forward of the head's axis, and below the chin
APART = 0.016                            # each half starts this far back from where it ends when the buckle is fastened
FRONT_Q: dict = {}
PUSH_S = 14.0                            # seconds the two halves are pushed together
FEEL = (0.010, 0.003)                    # while they are, the plug is moved this far to and fro across the socket's mouth: sideways, and through its thickness
SOCKET_UP = 0.008                        # the socket is held this far toward its strap end
PLUG_UP = 0.003                          # ... and the plug this far


def import_kit():
    import helmkit as K

    return K


def half_frames(K):
    """Each half's rotation hanging (the same for both) and fastened under the chin: the plug's, then the socket's."""
    w = np.array([math.cos(TILT), 0.0, -math.sin(TILT)])         # the buckle's width: toward the neck and down
    out = {}
    for kind, x in (("plug", np.array([0.0, 1.0, 0.0])), ("socket", np.array([0.0, -1.0, 0.0]))):
        out[kind] = np.column_stack([x, w, np.cross(x, w)])
    return K.hang_frame(), out


def take_rot() -> np.ndarray:
    """A hand pointing away from the robot and LEAN down, its fingers closing across y."""
    return frame((math.cos(LEAN), 0.0, -math.sin(LEAN)), (0.0, -1.0, 0.0))


def chin_targets(T, K, apart: float) -> dict:
    """Each half's origin when the buckle is under the chin, ``apart`` short of fastened on each side."""
    c = T.head_pos() + np.array([UNDER_CHIN[0], 0.0, K.RISE + K.CHIN[1] + UNDER_CHIN[1]])
    return {"plug": c + np.array([0.0, -(K.MATE / 2 + apart), 0.0]), "socket": c + np.array([0.0, K.MATE / 2 + apart, 0.0])}


def fasten(T, left, right, settle: float = 1.0, push: bool = True, release: bool = True):
    """Take both hanging buckle halves, bring them under the chin and push them together."""
    K = import_kit()
    hang, mate = half_frames(K)
    rt = take_rot()
    G = hang.T @ rt                                              # the hand's rotation in the half's frame
    sp, sq = T.helmet_start() if T.RIG == "probe" else K.seated_pose(T.head_pos())
    rot = K._rotation(sq)
    plan = {}
    for hand, side, kind, hold in ((left, 1.0, "socket", np.array([-SOCKET_UP, 0.0, 0.0])), (right, -1.0, "plug", np.array([-PLUG_UP, 0.0, 0.0]))):
        _, halves = K.strap_start(sp + rot @ K.divider(side))
        pos = halves[kind][0] + hang @ hold
        plan[hand.name] = (hand, kind, hold, pos)
    # 1 to 3. one hand at a time: to its half from the robot's side, open; close on it; draw it out from beside the
    # neck; then up under the chin, turning the half to lie under it (the strap is too short to go round by the front)
    goal = chin_targets(T, K, APART)
    sags, ends = {}, {}
    for n in ("right", "left"):
        h, kind, hold, p = plan[n]
        out = p + np.array([-0.050, 0.004 * (1 if n == "left" else -1), 0.030])
        # from the rest pose, by a point 5 cm out to the side and 10 cm up, which keeps the arm clear of the helmet
        from yam_arena.constants import READY

        side = 1.0 if n == "left" else -1.0
        pre = p - BACK * rt[:, 2] + (0.0, 0.0, 0.010)
        yield from h.move_joints(np.array(READY, float), 1.5, grip=gap(0.036))
        q0 = best_ik(h, pre, rt)
        keep = h.q.copy()
        h.q = q0.copy()
        qs = best_ik(h, pre + np.array([0.0, side * 0.050, 0.100]), rt)
        h.q = keep
        yield from h.move_joints(qs, 2.0, grip=gap(0.036))
        yield from h.move_joints(q0, 1.5, grip=gap(0.036))
        yield from wait(settle)
        sags[n] = Sag(h)
        sags[n].want, sags[n].rot = h.pos.copy(), rt
        yield from glide(sags[n], p, 1.5, rt)
        yield from h.set_grip(gap(PINCH), 0.8)
        yield from wait(0.3)
        yield from glide(sags[n], out, 1.5, rt)
        ends[n] = (goal[kind] + mate[kind] @ hold, mate[kind] @ G)
        q = best_ik(h, ends[n][0] + sags[n].bias, ends[n][1])
        yield from h.move_joints(q, 3.0)
        b = sags[n].bias                                         # start the sag correction afresh from the new attitude
        sags[n] = Sag(h)
        sags[n].bias = b
        sags[n].want, sags[n].rot = ends[n][0], ends[n][1]
        FRONT_Q[n] = best_ik(h, ends[n][0] + np.array([-0.050, 0.0, -0.010]), ends[n][1])
        for _ in range(round(0.5 * CONTROL_HZ)):
            sags[n].to(ends[n][0], ends[n][1])
            yield
    yield from wait(0.5)
    if not push:                                                 # control: the halves are let go side by side, not pushed home
        yield from wait(1.0)
        yield from together(*(h.set_grip(gap(0.035), 0.8) for h, _, _, _ in plan.values()))
        yield from together(*(plan[n][0].move_joints(FRONT_Q[n], 1.5) for n in plan))
        return
    # 4. together: each hand is sent to where its half is when the buckle is fastened, and leans on it until it gets there
    done = chin_targets(T, K, -0.0015)
    from yam_arena import ik

    n_push = round(PUSH_S * CONTROL_HZ)
    for k in range(1, n_push + 1):
        along = ik.smoothstep(min(1.0, k / (0.2 * n_push)))
        t = k / CONTROL_HZ
        fade = 1.0 if k < 0.55 * n_push else max(0.0, (0.70 * n_push - k) / (0.15 * n_push))     # the last 30 percent is a plain push
        for n in plan:
            _, kind, hold, _ = plan[n]
            goal_n = done[kind] + mate[kind] @ hold
            feel = np.zeros(3)
            if n == "right":                                     # the plug feels for the socket's mouth: small circles across it
                feel = fade * (FEEL[0] * math.sin(2 * math.pi * t / 2.4) * mate[kind][:, 1] + FEEL[1] * math.sin(2 * math.pi * t / 0.9) * mate[kind][:, 2])
            sags[n].to(ends[n][0] + along * (goal_n - ends[n][0]) + feel, ends[n][1])
        yield
    if not release:                                              # control: the hands keep hold of the fastened buckle
        return
    # 5. let go and draw back
    yield from together(*(h.set_grip(gap(0.035), 0.8) for h, _, _, _ in plan.values()))
    yield from together(*(plan[n][0].move_joints(FRONT_Q[n], 1.5) for n in plan))


def rim_hold(K):
    """The right hand's hold on the helmet: the tool point in the helmet's frame, and the hand's rotation when the
    helmet faces the robot."""
    d = np.array([math.cos(DIP) * math.cos(PHI), math.cos(DIP) * math.sin(PHI), -math.sin(DIP)])
    side = np.cross((0.0, 0.0, 1.0), d)
    side /= np.linalg.norm(side)
    g = np.array([-(K.A_OUT - RIM_IN) * math.cos(PHI), -(K.B_OUT - RIM_IN) * math.sin(PHI), RIM_UP])
    return g, frame(d, np.cross(d, side))


FRONT_X = 0.150                          # the helmet comes round by the front of the head: its middle this far from the robot
PARK = 0.80                              # the left arm swings this far (rad) out of the helmet's way
CARRY: dict = {}                         # for offline checks: when the right hand has the helmet


def park_left(left, back: bool = False):
    from yam_arena.constants import READY

    q = np.array(READY, float)
    if not back:
        q[0] += PARK
    yield from left.move_joints(q, 2.0, grip=1.0)


def place_helmet(T, left, right, let_go: bool = True, askew: float = 0.0):
    """Take the helmet off its stand by its front rim, carry it round by the front of the head and lower it on."""
    K = import_kit()
    g, R = rim_hold(K)
    d = R[:, 2]
    start = T.helmet_start()[0] + g
    seat = K.seated_pose(T.head_pos())[0] + g
    R_end = R
    if askew:                                                    # control: the helmet is turned on the way and set down askew
        c, sn = math.cos(math.radians(askew)), math.sin(math.radians(askew))
        turn = np.array([[c, -sn, 0.0], [sn, c, 0.0], [0.0, 0.0, 1.0]])
        seat = K.seated_pose(T.head_pos())[0] + turn @ g
        R_end = turn @ R
    high = seat[2] + LIFT
    pre = start - 0.060 * d + (0.0, 0.0, 0.010)
    q0 = best_ik(right, pre, R)
    keep = right.q.copy()
    right.q = q0.copy()
    qs = best_ik(right, pre + np.array([-0.040, -0.200, 0.060]), R)       # by the front of the head, clear of it
    right.q = keep
    yield from together(park_left(left), chain(right.move_joints(qs, 2.0, grip=gap(0.060)), right.move_joints(q0, 2.0, grip=gap(0.060))))
    s = Sag(right)
    s.want, s.rot = right.pos.copy(), R
    yield from glide(s, start, 1.5, R)
    yield from right.set_grip(gap(RIM_GAP), 0.8)
    yield from wait(0.3)
    CARRY["on"] = True
    yield from glide(s, np.array([start[0], start[1], high]), 4.0, R)
    yield from glide(s, np.array([FRONT_X + g[0], T.head_pos()[1] + g[1], high]), 4.0, R)
    yield from wait(1.0)
    if askew:
        yield from turn_to(s, np.array([seat[0], seat[1], high]), R_end, 3.0)
    else:
        yield from glide(s, np.array([seat[0], seat[1], high]), 3.0, R)
    yield from wait(1.0)
    yield from glide(s, seat + (0.0, 0.0, LET_GO), 2.5, R_end)
    for _ in range(round(1.0 * CONTROL_HZ)):                     # hold it down there: its back is on the head, its front comes level
        s.to(seat + (0.0, 0.0, LET_GO), R_end)
        yield
    if not let_go:
        return
    yield from right.set_grip(gap(0.060), 0.8)
    CARRY["on"] = False
    yield from wait(0.3)
    yield from together(right.move(right.pos - 0.080 * R_end[:, 2], 1.5), park_left(left, back=True))


def turn_to(sag, target, rot, seconds: float):
    """Generator: take the hand to ``target`` while turning it to ``rot``, correcting for sag on the way."""
    from yam_arena import ik

    start = sag.want if sag.want is not None else sag.hand.pos.copy()
    r0 = sag.rot if sag.rot is not None else sag.hand.rot.copy()
    n = max(1, round(seconds * CONTROL_HZ))
    for k in range(1, n + 1):
        s = ik.smoothstep(k / n)
        sag.to(start + s * (np.asarray(target, float) - start), ik.slerp_matrix(r0, rot, s))
        yield


def go_home(hand, seconds: float = 2.5):
    """Generator: straight back to where the hand started, then exactly to its starting joint angles."""
    from yam_arena.constants import READY

    pos, rot = HOME[hand.name]
    yield from hand.move(pos, seconds, rot=rot, grip=1.0)
    yield from hand.move_joints(np.array(READY, float), 0.5, grip=1.0)


def script(T, left, right, mode: str = "full", idle_s: float = 60.0):
    """The demo as a generator: one yield per control step."""
    if mode == "still":
        yield from wait(idle_s)
        return
    HOME.update({h.name: (h.pos.copy(), h.rot.copy()) for h in (left, right)})
    if mode == "probe":
        yield from fasten(T, left, right)
        yield from together(go_home(left), go_home(right))
        yield from wait(2.0)
        return
    yield from place_helmet(T, left, right, let_go=mode != "held", askew=-30.0 if mode == "askew" else 0.0)
    if mode == "held":
        yield from wait(3.0)
        return
    if mode in ("helmet", "askew"):
        yield from go_home(right)
        yield from wait(3.0)
        return
    yield from wait(3.0)                                         # the straps stop swinging
    yield from fasten(T, left, right, push=mode != "apart", release=mode != "hold")
    if mode == "hold":
        yield from wait(3.0)
        return
    yield from together(go_home(left), go_home(right))
    yield from wait(3.0)
