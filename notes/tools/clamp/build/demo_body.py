TOOL: dict = {}                          # where each hand's tool point actually is (updated every control step)
TOOLR: dict = {}                         # ... and how the hand is actually turned (its rotation, as the robot measures it)
UP = np.array([0.0, 0.0, 1.0])
DOWN = (0.0, 0.0, -1.0)
GAIN, BIAS_MAX = 0.25, 0.020             # how fast, and how far, a hand corrects for its own sag
GAIN_R, TWIST_MAX = 0.15, math.radians(10.0)    # ... and for the tilt a load gives it
PAD_TIP = 0.013                          # the fingertips' ends are this far past the tool point

# -- the gasket ----------------------------------------------------------------------------------------------------------
PINCH_UP = 0.008                         # the tool point above the gasket's middle plane: its rim is then on the pads' flats
G_OPEN, G_HOLD = 0.064, 0.047            # pads astride the 50.5 mm gasket, and commanded onto it
G_OVER = 0.010                           # the gasket is carried this far above where it will lie
G_DROP = 0.0015                          # ... and let go this far above it
G_OFF = 0.008                            # (a control run) the gasket is laid this far off the middle
# -- the elbow -----------------------------------------------------------------------------------------------------------
HOLD_X = 0.040                           # the left hand takes the elbow's lower leg this far from its upright axis: on the bend,
#                                          clear of the lower flange; the hand is rolled so that its pads lie along the tube there
E_SETTLE = (0.0031, 0.0018)              # the elbow settles this far along x and y in the closing pads (seen in the simulator)
E_OPEN, E_HOLD = 0.062, 0.022            # pads astride the 38 mm tube, and commanded onto it (40 N)
E_LEAD = 0.100                           # the left hand comes in from this far to the left
E_FREE, E_ASIDE = 0.010, 0.046           # out of the rack: up this far, then away from the robot this far (past the prongs' ends)
E_UNDER = 0.020                          # the elbow is brought under the outlet this far below where it will sit
E_PUSH = 0.003                           # ... and pushed up this far past it
E_LOW = 0.015                            # (a control run) the elbow is held this far short of the outlet
E_DOWN, E_OUT = 0.010, 0.060             # letting go: the hand sinks this far, then backs off this far
PROP_UNDER, PROP_PUSH = 0.015, 0.008     # then it props the elbow: shut fingers come in this far under the lower flange's rim, and push up this far past it
FINGER_HALF = 0.0054                     # half the shut fingers' height at their tips
# -- the clamp -----------------------------------------------------------------------------------------------------------
GRIP_R = 0.036                           # the tool point's distance from the ring's middle on the held half: the fingertips end 4 mm from the tube
C_OPEN, C_HOLD = 0.045, 0.001            # pads astride the 19 mm ring, and commanded hard onto it (45 N): the clamp hangs to one side of the hand
C_LEAD = 0.085                           # the right hand slides onto the ring from this far toward the robot
PRE = 0.075                              # the held half goes onto the joint from this far to the right
C_PUSH = 0.002                           # ... and is pushed on this far past its seat
C_BACK = 0.085                           # the tool point's distance to the right of the joint's axis once it has let go
TURN_AT = (-0.060, -0.110)               # where the right hand turns from pointing left toward the nut, from the joint's axis (x, y)
NUT_LEAD = 0.022                         # it comes onto the nut along the bolt from this far back
BEHIND, SW_Y, SW_END = 0.112, 0.020, 0.057   # the sweep: the tool point starts this far behind the axis, this far left of it, and ends here
SWEPT = 59.0                             # the sweep leaves the clamp open about this far (degrees): where the shut fingers' side meets the ring
OUT_HIGH = 55.0                          # the bolt is held out this far while the swing half closes, to pass the other lug
POINT_MAX = 85.0                         # the right hand never points further right than this many degrees from straight left
W_OPEN, W_HOLD = 0.070, 0.034            # pads astride the 44 mm wings, and commanded onto their tips
W_LEAD = 0.060                           # the hand comes onto the wings from this far back
TIP_BACK = 0.003                         # on the nut, the tool point is this far beyond the wings' middle: the fingertips stay clear of the ring
BITES, BITE_DEG, TURN_RATE = 3, 180.0, 60.0   # after the first quarter turn, half a turn at a time; degrees a second
N_OPEN = 0.062                           # pads this far apart to turn back round the wings


def level(approach, roll_deg: float = 0.0) -> np.ndarray:
    """A level hand's rotation: its fingers point along ``approach`` (horizontal); at roll 0 one finger is above the
    other, and the roll (degrees) turns the hand clockwise about ``approach`` as seen from behind it."""
    a = np.asarray(approach, float) / np.linalg.norm(approach)
    t = math.radians(roll_deg)
    return frame(a, UP * math.cos(t) + np.cross(a, UP) * math.sin(t))


def rotvec(rot) -> np.ndarray:
    """A rotation as its axis times its angle (rad)."""
    c = max(-1.0, min(1.0, (float(np.trace(rot)) - 1.0) / 2.0))
    a = math.acos(c)
    if a < 1e-9:
        return np.zeros(3)
    return np.array([rot[2, 1] - rot[1, 2], rot[0, 2] - rot[2, 0], rot[1, 0] - rot[0, 1]]) * a / (2.0 * math.sin(a))


def turn_of(vec) -> np.ndarray:
    a = float(np.linalg.norm(vec))
    return np.eye(3) if a < 1e-12 else axis_turn(vec, math.degrees(a))


class Sag:
    """Slowly offsets the hand's command by its measured error, in place and in tilt, so that its tool point ends up
    where it is wanted and the hand stands as it is wanted (a loaded arm sags and its wrist gives). While ``frozen``
    (the hand is pressing on something) the offsets stay as they are."""

    def __init__(self, hand):
        self.hand, self.bias, self.want, self.frozen = hand, np.zeros(3), None, False
        self.twist, self.rwant = np.zeros(3), None

    def to(self, pos, rot):
        if self.want is not None and not self.frozen:
            self.bias = np.clip(self.bias + GAIN * (self.want - TOOL[self.hand.name]), -BIAS_MAX, BIAS_MAX)
            if self.hand.name in TOOLR:
                self.twist = self.twist + GAIN_R * rotvec(self.rwant @ TOOLR[self.hand.name].T)
                size = float(np.linalg.norm(self.twist))
                if size > TWIST_MAX:
                    self.twist *= TWIST_MAX / size
        self.want, self.rwant = np.asarray(pos, float), np.asarray(rot, float)
        self.hand._solve(self.want + self.bias, turn_of(self.twist) @ self.rwant)


