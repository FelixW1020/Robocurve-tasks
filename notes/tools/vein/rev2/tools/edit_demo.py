p='demo.py'; s=open(p).read()
def cut(s, a, b, new):
    i=s.index(a); j=s.index(b, i+len(a)); return s[:i]+new+s[j:]
def sub(s, old, new):
    assert s.count(old)==1, (s.count(old), old[:60]); return s.replace(old,new)

s=cut(s,'"""Demo for the needle-stick task','from __future__ import annotations','''"""Demo for the needle-stick task, run in the yam_arena embodiment.

    python demo.py task.py out_dir [--window] [--max-steps 800] [--no-record]
                   [--mode full|notraction|release|letgo|steep|through|still]

1. The right hand, closed and leaning 45 degrees toward the wrist, presses its fingertips on the forearm's skin
   11 cm below the elbow crease and draws it about 1 cm toward the wrist: the vein is held. It stays there.
2. Meanwhile the left hand, pointing straight down, takes the tube holder out of its cradle across the barrel, lifts
   it, carries it over to the arm and tips it until the needle points up the arm, 25 degrees below level, bevel up.
3. The left hand brings the needle's tip to 2 cm short of the skin on the needle's own line and goes forward slowly
   until it stops moving: the point is on the skin. It keeps pushing until the skin gives (it feels its own hand move
   on), eases off at once, goes on a set distance from where the skin was, and then leaves its command alone.

Controls: ``--mode notraction`` presses the skin but does not draw it; ``--mode release`` lets the skin go once the
needle is in the vein; ``--mode letgo`` lets go of the holder once the needle is in the vein; ``--mode steep`` goes in
at 45 degrees; ``--mode through`` goes on to 18 mm of needle; ``--mode still`` keeps both arms still. With
``VEIN_BEVEL=down`` the holder starts turned over in its cradle, so the same moves put the needle in bevel down.

Every target comes from the layout constants in the task file and the sizes in ``veinkit.py``. The only feedback is
each hand's own measured position (the robot's proprioception): to correct for the arm's sag, to find the skin (the
hand stops) and to tell when the skin has given (the hand moves on). The demo never reads a part's state.
"""
''')
s=sub(s,'''AIM = 0.0040                             # the tip is sent this far under the skin (it ends about 1 mm short of that)
BELOW = 0.130                            # the anchoring fingertips press this far below the crease
PRESS = 0.003                            # ... sent this far into the skin''','''AIM = 0.0038                             # how far under the skin the tip is to end
BELOW = 0.110                            # the anchoring fingertips press this far below the crease
PRESS = 0.012                            # ... sent this far into the skin, to press on it
DRAW = 0.012                             # ... and are then sent this far toward the wrist, drawing the skin with them
APPROACH, CREEP = 0.00025, 0.00015       # m per control step: toward the skin, and on through the tissue
STALL = 0.004                            # the hand is this far behind its command and not moving: it is on the skin
LEAD_SKIN, LEAD_IN = 0.030, 0.008        # the most the command leads the hand: to pierce the skin, and once through''')
s=cut(s,'def anchor_point(T) -> np.ndarray:','def take(T, left):','''def anchor_point(T) -> np.ndarray:
    """The right hand's tool point with its closed fingertips pressed on the forearm's skin over the vein."""
    K = T.K
    skin = T.arm_pos() + (0.0, -BELOW, K.fore_top(-BELOW) + K.PATCH_GAP + K.PATCH_T)
    return skin - R_ANCHOR[:, 2] * (0.013 - PRESS)


def anchor(T, right, draw: bool = True):
    """Press on the skin below the site and (unless ``draw`` is False) draw it toward the wrist."""
    p = anchor_point(T)
    yield from right.move(p + (0.0, -0.040, 0.090), 2.5, rot=R_ANCHOR, grip=0.0)
    yield from right.move(p + (0.0, 0.0, 0.030), 1.2, rot=R_ANCHOR)
    yield from right.move(p, 1.0, rot=R_ANCHOR)
    if draw:
        yield from right.move(p + DRAW * T.K.patch_axis(), 1.2, rot=R_ANCHOR)


def push_in(T, left, bias, rot, deg: float, goal: float, note: dict):
    """Generator: the stick. The hand is commanded along the needle's line; ``a`` is how far its own measured tool
    point has gone along that line (0 where the layout puts the skin). It goes forward until it stalls (the point is
    on the skin, at ``a0``), pushes until it has moved on past the skin's thickness (the skin has given), eases off,
    goes on to ``goal`` past ``a0``, then sets its command to where it is and stops."""
    K = T.K
    n = rot[:, 1]
    skin = T.arm_pos() + (0.0, 0.0, K.SKIN_H)
    base = tool_for_tip(T, skin, rot)
    meas = lambda: float((TOOL["left"] - base) @ n)                     # noqa: E731
    cmd = lambda a: left._solve(base + a * n + bias, rot)               # noqa: E731
    a_cmd, hist, a0 = -SHORT, [], None
    for _ in range(600):                                 # 1: forward until the hand stalls on the skin
        a = meas()
        hist = (hist + [a])[-5:]
        if len(hist) == 5 and a_cmd - a > STALL and hist[-1] - hist[0] < 0.0004:
            a0 = a
            break
        a_cmd = min(a_cmd + APPROACH, a + LEAD_SKIN)
        cmd(a_cmd)
        yield
    if a0 is None:
        return
    pierce = K.IN_SKIN / math.sin(math.radians(deg))     # the skin's thickness along the needle
    for _ in range(400):                                 # 2: push until the skin gives
        a = meas()
        if a - a0 >= pierce + 0.0005:
            break
        a_cmd = min(a_cmd + APPROACH, a + LEAD_SKIN)
        cmd(a_cmd)
        yield
    a_cmd = meas() + 0.001                               # ease off at once
    cmd(a_cmd)
    yield
    for _ in range(600):                                 # 3: on to the set distance past the skin
        a = meas()
        if a - a0 >= goal - 0.0003:
            break
        a_cmd = min(a_cmd + CREEP, a + LEAD_IN)
        cmd(a_cmd)
        yield
    cmd(meas())                                          # 4: the command goes to where the hand is, and stays
    note.update(a0_mm=round(1000 * a0, 2), end_mm=round(1000 * meas(), 2))
    yield


''')
s=cut(s,'    deg = 45.0 if mode == "steep" else ANGLE','def _write_mp4(frames, path: Path) -> None:','''    deg = 45.0 if mode == "steep" else ANGLE
    rot = stick_frame(deg)
    n = rot[:, 1]
    skin = T.arm_pos() + (0.0, 0.0, K.SKIN_H)                 # where the needle is to cross the skin
    goal = (0.018 if mode == "through" else AIM / math.sin(math.radians(deg)))
    yield from together(take(T, left), anchor(T, right, draw=mode != "notraction"))
    # over to the arm, high, turning the needle down the arm; then down to 2 cm short of the skin on the needle's line
    yield from left.move(tool_for_tip(T, skin - 0.035 * n + (0.0, 0.0, 0.050), rot), 3.0, rot=rot)
    ls = Sag(left)
    yield from glide(ls, tool_for_tip(T, skin - 0.035 * n + (0.0, 0.0, 0.050), rot), 0.3, rot)
    yield from glide(ls, tool_for_tip(T, skin - SHORT * n, rot), 2.0, rot)
    yield from settle(ls, 0.8, rot)
    yield from push_in(T, left, ls.bias.copy(), rot, deg, goal, NOTE)        # in along the needle's line, by feel
    yield from wait(0.5)
    if mode == "release":                # control: the skin is let go as soon as the needle is in the vein
        p = anchor_point(T)
        yield from right.move(p + (0.0, -0.040, 0.090), 1.0, rot=R_ANCHOR)
    elif mode == "letgo":                # control: the holder is let go once the needle is in the vein
        yield from left.set_grip(gap(OPEN), 0.6)
        yield from left.move(left.pos + (0.0, 0.0, 0.060), 1.2, rot=rot)
    # from here the left hand's command is left alone, so that the needle stays still
    yield from wait(idle_s)


NOTE: dict = {}                          # what the stick felt (for the log)


''')
s=sub(s,'''              "start": start, "end": {"task": T.report(states()), "places": places(states())}, "trace": trace}''','''              "start": start, "end": {"task": T.report(states()), "places": places(states())}, "felt": dict(NOTE),
              "trace": trace}''')
s=sub(s,'''    names = [T.HOLDER]''','''    names = [T.HOLDER, T.PATCH]''')
s=sub(s,'''    ap.add_argument("--max-steps", type=int, default=700)''','''    ap.add_argument("--max-steps", type=int, default=800)''')
s=sub(s,'''choices=("full", "noanchor", "release", "steep", "through", "still"))''','''choices=("full", "notraction", "release", "letgo", "steep", "through", "still"))''')
s=s.replace('def run(task_path: str, out_dir: str, max_steps: int = 700,','def run(task_path: str, out_dir: str, max_steps: int = 800,')
open(p,'w').write(s); print('written')
