TOOL: dict = {}                          # where each hand's tool point actually is (updated every control step)

R_LEVEL = frame((1.0, 0.0, 0.0), (0.0, -1.0, 0.0))        # a level hand pointing away from the robot, fingers side by side
LEAN = math.radians(60.0)
R_PUSH = frame((math.sin(LEAN), 0.0, -math.cos(LEAN)), (0.0, -1.0, 0.0))   # the pushing hand leans 60 degrees forward
# The closed fingers' upper edge in a level hand, from the robot's collision shapes: metres forward of the tool point,
# metres above it. The fingers taper to their tips; behind them the palm is level with their roots.
PROFILE = ((0.013, 0.0062), (0.010, 0.0077), (0.000, 0.0137), (-0.020, 0.0199), (-0.040, 0.0295), (-0.060, 0.0340),
           (-0.081, 0.0340), (-0.144, 0.0330))
TIP_AT = 0.115                           # the fingertips go under the sole this far forward of the shank's axis
LIFT = 50.0                              # degrees the lower leg is lifted forward while its plate comes down
LOWER_TO = 3.0                           # the hand goes on down to this far below where the foot comes to rest (degrees)
PUSH_UP = 0.110                          # the plate is pushed this far above its hinge line
PUSH_FROM, PUSH_TO = 0.050, -0.022       # the pushing hand's tool point, out from the hinge line: start and end
GAIN, BIAS_MAX = 0.25, 0.040             # how fast, and how far, a hand corrects for its own sag


def hand_under(T, side: float, deg: float, tip_at: float = TIP_AT, gap: float = 0.0) -> np.ndarray:
    """The tool point of a level hand whose closed fingers lie against the sole of a leg lifted ``deg`` degrees, their
    tips ``tip_at`` m forward of the shank's axis (``gap`` m short of touching)."""
    K = T.K
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    knee = T.knee_world(side)
    origin = knee + np.array([-K.SOLE_DOWN * s, 0.0, -K.SOLE_DOWN * c])     # where the shank's axis meets the sole
    along = np.array([-c, 0.0, s])                                          # along the sole toward the toes
    into = np.array([s, 0.0, c])                                            # from the sole up into the foot
    prof = np.array([[x, 0.0, z] for x, z in PROFILE])
    tcp = origin + tip_at * along - prof[0]
    pts = tcp + prof - origin
    under = (pts @ along >= -K.HEEL_BACK) & (pts @ along <= K.FOOT_L - K.HEEL_BACK)
    return tcp - (float((pts @ into)[under].max()) + gap) * into


class Sag:
    """Slowly offsets a hand's command by its measured error, so that its tool point ends up where it is wanted."""

    def __init__(self, hand):
        self.hand, self.bias, self.want = hand, np.zeros(3), None

    def to(self, pos, rot):
        if self.want is not None:
            self.bias = np.clip(self.bias + GAIN * (self.want - TOOL[self.hand.name]), -BIAS_MAX, BIAS_MAX)
        self.want = np.asarray(pos, float)
        self.hand._solve(self.want + self.bias, rot)


def glide(sag, target, seconds: float, rot):
    """Generator: take the hand's tool point in a straight line to ``target``, correcting for sag on the way."""
    from yam_arena import ik

    start = sag.want if sag.want is not None else sag.hand.pos.copy()
    n = max(1, round(seconds * CONTROL_HZ))
    for k in range(1, n + 1):
        sag.to(start + ik.smoothstep(k / n) * (np.asarray(target, float) - start), rot)
        yield


def sweep(T, sag, side: float, a0: float, a1: float, seconds: float):
    """Generator: the supporting hand follows the sole as the leg goes from ``a0`` to ``a1`` degrees of lift."""
    from yam_arena import ik

    n = max(1, round(seconds * CONTROL_HZ))
    for k in range(1, n + 1):
        sag.to(hand_under(T, side, a0 + (a1 - a0) * ik.smoothstep(k / n)), R_LEVEL)
        yield


def push_point(T, side: float, out: float) -> np.ndarray:
    """The pushing hand's tool point: ``out`` m outside the plate's hinge line, toward the front of the plate."""
    h = T.hinge_world(side)
    return np.array([h[0] - 0.030, h[1] + side * out, h[2] + PUSH_UP])


def one_side(T, name: str, holder, pusher, steps: str = "all"):
    """One foot: ``holder`` (the arm on the other side) lifts and holds the leg from under the foot, ``pusher`` (the
    arm on this side) tips the plate over from outside, the foot is lowered onto the plate, both arms go back."""
    from yam_arena.constants import READY

    side = T.SIDES[name]
    rest = math.degrees(T.K.rest_lift())
    ready = np.array(READY, float)
    # the pushing hand stands by outside the upright plate; the holding hand comes in low in front of the toes
    stand = push_point(T, side, PUSH_FROM + 0.030)
    start = hand_under(T, side, 0.0, gap=0.012)
    first = start + (-0.110, 0.0, -0.020)
    moves = [holder.move_joints(best_ik(holder, first, R_LEVEL), 2.5, grip=0.0)]
    if steps != "drop":
        moves.append(pusher.move_joints(best_ik(pusher, stand, R_PUSH), 2.5, grip=0.0))
    yield from together(*moves)
    hs = Sag(holder)
    yield from glide(hs, first, 0.4, R_LEVEL)
    yield from glide(hs, start, 1.5, R_LEVEL)
    yield from glide(hs, hand_under(T, side, 0.0), 0.6, R_LEVEL)
    yield from sweep(T, hs, side, 0.0, LIFT, 4.5)                    # lift the leg forward
    yield from wait(0.6)
    if steps == "drop":                                              # control: take the hand away and let the leg fall
        yield from glide(hs, hs.want + (-0.100, 0.0, -0.060), 0.5, R_LEVEL)
        yield from wait(3.0)
        return
    ps = Sag(pusher)
    yield from glide(ps, push_point(T, side, PUSH_FROM), 0.5, R_PUSH)
    yield from glide(ps, push_point(T, side, PUSH_TO), 1.4, R_PUSH)  # tip the plate past upright: it falls onto its stop
    yield from glide(ps, push_point(T, side, PUSH_FROM + 0.030), 0.8, R_PUSH)
    yield from wait(1.0)
    if steps == "held":                                              # control: the leg is left held up
        yield from pusher.move_joints(ready, 2.5, grip=1.0)
        return
    yield from together(sweep(T, hs, side, LIFT, rest - LOWER_TO, 4.5), pusher.move_joints(ready, 2.5, grip=1.0))
    yield from wait(0.4)
    yield from glide(hs, hs.want + (-0.110, 0.0, -0.010), 1.2, R_LEVEL)      # out from under the toes, toward the robot
    yield from holder.move_joints(ready, 2.5, grip=1.0)


def script(T, left, right, mode: str = "full", idle_s: float = 60.0):
    """The demo as a generator: one yield per control step."""
    if mode == "still":
        yield from wait(idle_s)
        return
    if mode == "plate":
        # control: the plate is tipped over while the foot still hangs in its way
        from yam_arena.constants import READY

        side = T.SIDES["right"]
        yield from left.move_joints(best_ik(left, push_point(T, side, PUSH_FROM + 0.030), R_PUSH), 2.5, grip=0.0)
        ps = Sag(left)
        yield from glide(ps, push_point(T, side, PUSH_FROM), 0.5, R_PUSH)
        yield from glide(ps, push_point(T, side, PUSH_TO), 1.4, R_PUSH)
        yield from glide(ps, push_point(T, side, PUSH_FROM + 0.030), 0.8, R_PUSH)
        yield from left.move_joints(np.array(READY, float), 2.5, grip=1.0)
        yield from wait(3.0)
        return
    # the manikin's right foot (on the robot's left): the right arm reaches across and holds, the left arm tips the plate
    yield from one_side(T, "right", right, left, {"held": "held", "drop": "drop"}.get(mode, "all"))
    if mode in ("one", "held", "drop"):
        yield from wait(3.0)
        return
    yield from one_side(T, "left", left, right)
    yield from wait(3.0)


