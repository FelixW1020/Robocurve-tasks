"""Demo for the bike-helmet task, run in the yam_arena embodiment.

    python demo.py task.py out_dir [--window] [--max-steps 1650] [--no-record]
                                   [--mode full|still|helmet|held|askew|apart|hold|probe]

1. The left arm swings aside. The right hand goes round by the front of the head to the helmet on its stand and takes
   it by its front right rim: one pad in the vent slot above the rim, the other under the rim, pointing at the helmet's
   middle and 20 degrees down, so that the helmet's weight is carried by the length of the pads.
2. It lifts the helmet, brings it round by the front of the head (one strap passes on each side of the head) and
   lowers it until its rim is where it sits; holds it there a second, lets go and draws back.
3. One hand at a time (the right, then the left), from its rest pose by a point out to the side: to its hanging
   buckle half from the robot's side, pads on the half's flat faces; out from beside the neck; up under the chin,
   turning the half to lie flat there. The strap is too short to go round by the front of the face.
4. Both hands push the halves together. Each is sent to where its half is when the buckle is fastened and leans on it
   until it gets there, while the plug is moved to and fro across the socket's mouth (10 mm sideways, 3 mm through
   its thickness) to find it. Then both let go, draw back and go home.

Controls: ``--mode still`` keeps both arms still (0); ``--mode held`` puts the helmet on and keeps hold of it (0);
``--mode askew`` sets it down turned 30 degrees (0.25); ``--mode helmet`` stops with the helmet on and level, buckle
open (0.5); ``--mode apart`` brings both halves under the chin and lets them go without pushing them together (0.5);
``--mode hold`` fastens the buckle and keeps hold of it (0.75). ``--mode probe`` is for the test rig (``HELM_RIG=probe``).

Every target comes from the layout constants in the task file and the sizes in ``helmkit.py``. The only feedback is
each hand's own measured position (the robot's proprioception), used to correct for the arm's sag. The demo never
reads a part's state.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

CONTROL_HZ = 20
FULL_OPEN = 0.0939                 # m between the pads at grip command 1.0



def frame(approach, closing) -> np.ndarray:
    """Tool rotation whose approach axis (z) and finger-closing axis (x) point along these world directions."""
    z = np.asarray(approach, float) / np.linalg.norm(approach)
    x = np.asarray(closing, float)
    x = x - z * (x @ z)
    x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])


def gap(width: float) -> float:
    """Grip command (1 open .. 0 closed) for a gap between the pads in metres."""
    return min(1.0, max(0.0, width / FULL_OPEN))


class Hand:
    """One arm: smooth moves (IK on the URDF), each starting where the last command left it."""

    def __init__(self, name: str, base_pos):
        from yam_arena import ik
        from yam_arena.constants import READY

        self.name, self.base = name, np.asarray(base_pos, float)
        self.q = np.array(READY, float)
        self.grip = 1.0
        self.pos, self.rot = ik.tcp_pose(self.q, self.base)
        self.cmd = np.r_[self.q, self.grip]
        self.worst_mm = self.worst_deg = 0.0

    def _solve(self, pos, rot) -> None:
        from yam_arena import ik

        q, pe, re = ik.solve(pos, ik.matrix_to_quat_xyzw(rot), self.q, base_pos=self.base, iters=60)
        self.q, self.pos, self.rot = q, np.asarray(pos, float), rot
        self.worst_mm = max(self.worst_mm, pe * 1000)
        self.worst_deg = max(self.worst_deg, float(np.degrees(re)))
        self.cmd = np.r_[q, self.grip]

    def move(self, pos, duration: float, rot=None, grip: float | None = None):
        """Generator: go in a straight line to ``pos`` (world, tool point) and ``rot``; ``grip`` 1 open .. 0 closed."""
        from yam_arena import ik

        p0, r0, g0 = self.pos.copy(), self.rot.copy(), self.grip
        r1 = r0 if rot is None else rot
        g1 = g0 if grip is None else grip
        n = max(1, round(duration * CONTROL_HZ))
        for k in range(1, n + 1):
            s = ik.smoothstep(k / n)
            self.grip = g0 + s * (g1 - g0)
            self._solve(p0 + s * (np.asarray(pos, float) - p0), ik.slerp_matrix(r0, r1, s))
            yield

    def set_grip(self, grip: float, duration: float = 0.5):
        """Generator: open or close to ``grip`` in place."""
        from yam_arena import ik

        g0 = self.grip
        n = max(1, round(duration * CONTROL_HZ))
        for k in range(1, n + 1):
            self.grip = g0 + ik.smoothstep(k / n) * (grip - g0)
            self.cmd = np.r_[self.q, self.grip]
            yield

    def move_joints(self, q_goal, duration: float, grip: float | None = None):
        """Generator: swing to joint angles ``q_goal``, every joint moving together."""
        from yam_arena import ik

        q0, g0 = self.q.copy(), self.grip
        g1 = g0 if grip is None else grip
        n = max(1, round(duration * CONTROL_HZ))
        for k in range(1, n + 1):
            s = ik.smoothstep(k / n)
            self.q, self.grip = q0 + s * (np.asarray(q_goal, float) - q0), g0 + s * (g1 - g0)
            self.pos, self.rot = ik.tcp_pose(self.q, self.base)
            self.cmd = np.r_[self.q, self.grip]
            yield


def wait(seconds: float):
    for _ in range(max(1, round(seconds * CONTROL_HZ))):
        yield


def chain(*gens):
    for g in gens:
        yield from g


def together(*gens):
    gens = [iter(g) for g in gens]
    while gens:
        for g in list(gens):
            try:
                next(g)
            except StopIteration:
                gens.remove(g)
        if gens:
            yield


def best_ik(hand, pos, rot):
    """Joint angles for ``pos``/``rot`` from the best of a few seeds (the hand's own, and its wrist turned either way)."""
    from yam_arena import ik

    best = None
    for q6 in (None, -1.0, 1.0):
        seed = hand.q.copy()
        if q6 is not None:
            seed[5] = q6
        q, pe, re = ik.solve(pos, ik.matrix_to_quat_xyzw(rot), seed, base_pos=hand.base, iters=400)
        cost = pe + 0.05 * re
        if best is None or cost < best[1]:
            best = (q, cost)
    return best[0]




GAIN, BIAS_MAX = 0.25, 0.100             # how fast, and how far, a hand corrects for its own sag
HOME: dict = {}
TOOL: dict = {}                          # where each hand's tool point actually is (updated every control step)

ROT: dict = {}                           # each hand's measured attitude (updated every control step)
RGAIN, TURN_MAX = 0.20, math.radians(10.0)   # how fast, and how far, a hand corrects its own droop in attitude


def rotvec(m) -> np.ndarray:
    """The turn (axis times angle, rad) that a rotation matrix makes."""
    m = np.asarray(m, float)
    c = max(-1.0, min(1.0, (m[0, 0] + m[1, 1] + m[2, 2] - 1.0) / 2.0))
    ang = math.acos(c)
    v = np.array([m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]])
    n = float(np.linalg.norm(v))
    return np.zeros(3) if n < 1e-9 else v / n * ang


def turned(w) -> np.ndarray:
    """The rotation matrix of a turn ``w`` (axis times angle, rad)."""
    ang = float(np.linalg.norm(w))
    if ang < 1e-9:
        return np.eye(3)
    k = np.asarray(w, float) / ang
    kx = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]])
    return np.eye(3) + math.sin(ang) * kx + (1.0 - math.cos(ang)) * (kx @ kx)


class Sag:
    """Slowly offsets a hand's command by its measured error, in place and in attitude, so that its tool point and
    its fingers end up where they are wanted under load."""

    def __init__(self, hand):
        self.hand, self.bias, self.want = hand, np.zeros(3), None
        self.turn, self.rot = np.zeros(3), None

    def to(self, pos, rot):
        name = self.hand.name
        if self.want is not None:
            self.bias = np.clip(self.bias + GAIN * (self.want - TOOL[name]), -BIAS_MAX, BIAS_MAX)
            have = ROT.get(name)
            if have is not None and self.rot is not None:
                err = rotvec(self.rot @ np.asarray(have, float).T)          # from where the hand is to where it is wanted
                if float(np.linalg.norm(err)) < math.radians(20.0):
                    self.turn = self.turn + RGAIN * err
                    size = float(np.linalg.norm(self.turn))
                    if size > TURN_MAX:
                        self.turn *= TURN_MAX / size
        self.want, self.rot = np.asarray(pos, float), np.asarray(rot, float)
        self.hand._solve(self.want + self.bias, turned(self.turn) @ self.rot)


def glide(sag, target, seconds: float, rot):
    """Generator: take the hand's tool point in a straight line to ``target``, correcting for sag on the way."""
    from yam_arena import ik

    start = sag.want if sag.want is not None else sag.hand.pos.copy()
    n = max(1, round(seconds * CONTROL_HZ))
    for k in range(1, n + 1):
        sag.to(start + ik.smoothstep(k / n) * (np.asarray(target, float) - start), rot)
        yield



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

def _write_mp4(frames, path: Path) -> None:
    import imageio

    with imageio.get_writer(path, fps=CONTROL_HZ, codec="libx264", quality=8, macro_block_size=None,
                            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"]) as w:
        for f in frames:
            w.append_data(f)


def run(task_path: str, out_dir: str, max_steps: int = 1500, record: bool = True, window: bool = False,
        hold_s: float = 2.5, mode: str = "full", every: int = 5, cam: tuple = (320, 176), top_cam: str | None = None) -> dict:
    from inspect_robots import Scene
    from inspect_robots.types import Action
    from inspect_robots_yam.packing import pack
    from yam_arena import station
    from yam_arena.inspect_embodiment import yam_arena_embodiment

    task_path = str(Path(task_path).resolve())
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    emb = yam_arena_embodiment(task=task_path, object_jitter=0, control_hz=CONTROL_HZ, cam_width=cam[0],
                               cam_height=cam[1], headless=not window, **({'top_cam': top_cam} if top_cam else {}))
    T = emb.task.module
    obs = emb.reset(Scene(id="helmet-demo", instruction=T.INSTRUCTION))
    left, right = Hand("left", station.BASES["left"]), Hand("right", station.BASES["right"])
    gen = script(T, left, right, mode, idle_s=max_steps / CONTROL_HZ)
    frames: dict[str, list] = {}
    trace = []
    names = list(T.TRACE)

    def snap_frames(o) -> None:
        if record:
            for name, img in o.images.items():
                frames.setdefault(name, []).append(np.asarray(img))

    def states():
        from yam_arena.scene import object_states   # importable only once the simulator has started

        return object_states(emb._env, names)

    def measure() -> None:
        from helmkit import finger_points

        TOOL["left"], TOOL["right"] = (np.asarray(p, float) for p in finger_points(emb._env))
        from helmkit import _np, _rotation

        for h in ("left", "right"):
            robot = emb._env.unwrapped.scene[f"{h}_robot"]
            ROT[h] = _rotation(_np(robot.data.body_link_pose_w)[0][list(robot.body_names).index("gripper")][3:7])

    def hands() -> dict:
        from helmkit import _np

        out_ = {}
        for h in (left, right):
            robot = emb._env.unwrapped.scene[f"{h.name}_robot"]
            q, jn = _np(robot.data.joint_pos)[0], list(robot.joint_names)
            out_[h.name] = {"tool_mm": [round(1000 * float(v), 1) for v in TOOL[h.name] - [0.0, 0.0, T.TOP]],
                            "want_mm": [round(1000 * float(v), 1) for v in h.pos - [0.0, 0.0, T.TOP]],
                            "gap_mm": round(1000 * sum(abs(float(q[jn.index(j)])) for j in ("joint7", "joint8")), 1),
                            "droop_deg": round(math.degrees(float(np.linalg.norm(rotvec(h.rot @ ROT[h.name].T)))), 1),
                            "joint_err_deg": [round(math.degrees(float(q[jn.index(f"joint{i + 1}")]) - float(h.q[i])), 1) for i in range(6)]}
        return out_

    def places(st) -> dict:
        mm = lambda v: [round(1000 * float(x), 1) for x in np.asarray(v, float) - [0.0, 0.0, T.TOP]]   # noqa: E731
        return {n: mm(st[n].pos) for n in names}

    snap_frames(obs)
    measure()
    start = {"task": T.report(states()), "places": places(states())}
    steps, ended, success, info = 0, None, False, {}
    while steps < max_steps:
        try:
            next(gen)
        except StopIteration:
            ended = steps if ended is None else ended
        res = emb.step(Action(data=pack(left.cmd, right.cmd)))
        steps += 1
        measure()
        info = res.info
        snap_frames(res.observation)
        if steps % every == 0:
            st = states()
            trace.append({"step": steps, "score": info.get("score"), "task": T.report(st), "hands": hands(),
                          "places": places(st)})
        if steps % 40 == 0 and trace:
            t = trace[-1]
            print(f"step {steps} score {t['score']} {t['task']} {t['hands']} {t['places']}", flush=True)
        if res.terminated:
            success = res.termination_reason == "success"
            break
        if ended is not None and steps - ended >= hold_s * CONTROL_HZ:
            break
    result = {"lot": T.LOT, "mode": mode, "task_score": 1.0 if success else float(info.get("score", 0.0) or 0.0),
              "success": success, "steps": steps, "script_steps": ended,
              "worst_ik": {h.name: {"mm": round(h.worst_mm, 2), "deg": round(h.worst_deg, 2)} for h in (left, right)},
              "start": start, "end": {"task": T.report(states()), "places": places(states())}, "trace": trace}
    if record:
        import imageio

        for name, fs in frames.items():
            _write_mp4(fs, out / f"demo_{name}.mp4")
        top = next((c for c in frames if "top" in c), next(iter(frames), None))
        if top:
            imageio.imwrite(out / "setup.png", frames[top][0])
    (out / "result.json").write_text(json.dumps(result, indent=2, default=lambda o: o.item()))
    print(json.dumps({k: v for k, v in result.items() if k != "trace"}), flush=True)
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("task")
    ap.add_argument("out")
    ap.add_argument("--max-steps", type=int, default=1500)
    ap.add_argument("--window", action="store_true", help="show the Isaac Sim window on the instance's desktop")
    ap.add_argument("--no-record", action="store_true")
    ap.add_argument("--mode", default="full", choices=MODES)
    ap.add_argument("--trace-every", type=int, default=5, help="steps between entries of the trace in result.json")
    ap.add_argument("--cam", default="320x176", help="recorded frame size, e.g. 640x352")
    ap.add_argument("--top-cam", default=None, choices=("calibrated", "demo"), help="the station's overhead camera setting")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.task).resolve().parent))
    run(a.task, a.out, a.max_steps, record=not a.no_record, window=a.window, mode=a.mode, every=a.trace_every,
        cam=tuple(int(v) for v in a.cam.split("x")), top_cam=a.top_cam)
