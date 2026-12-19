"""Demo for the door-chain task, run in the yam_arena embodiment.

    python demo.py task.py out_dir [--window] [--max-steps 2400] [--no-record] [--mode full|...]

The right hand works the chain; the left hand works the door.

1. The right hand, its fingers pointing at the door and 40 degrees down, pinches the parked stud by its disc with the
   upper corners of its fingertips, lifts it out of the holder's slot to the middle of the hole and draws it out.
2. It carries the stud to the keyhole at the hinge-side end of the plate's slot, puts the head through, slides the
   stud along the slot to its closed end, lets go and draws back.
3. The left hand takes the bar pull, swings the door open until the chain is nearly taut, pushes it shut, lets go.
4. The right hand takes the stud again, slides it back to the keyhole, draws it out, carries it to the holder, puts
   the head through the hole, lowers it into the slot below and lets go.

Controls: ``--mode on`` stops after step 2. ``--mode nopull`` leaves out step 3. ``--mode open`` stops after the
door has been pulled open (it is left open). ``--mode hang`` does everything but lets the stud go in front of the
holder instead of parking it. ``--mode still`` keeps both arms still. ``--mode probe`` is step 1 and the first half of
step 2 only (a build check).

The script is open loop. Every target comes from the layout constants in the task file and the sizes in
``chainkit.py``. The only feedback is each hand's own measured position and direction (the robot's proprioception),
used to correct for the arm's sag. The demo never reads the state of the door, the stud or the chain.
"""
from __future__ import annotations

import argparse
import json
import math
import os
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


def _rz(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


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


def both(*gens):
    """Generator: run several moves side by side until all have finished."""
    live = list(gens)
    while live:
        for g in list(live):
            try:
                next(g)
            except StopIteration:
                live.remove(g)
        if live:
            yield


def best_ik(hand, pos, rot):
    """Joint angles for ``pos``/``rot`` from the best of a few seeds: the one that leaves the joints most room."""
    from yam_arena import ik

    seeds = [hand.q.copy()]
    for q6 in (-1.5, -0.7, 0.7, 1.5):
        s = hand.q.copy()
        s[5] = q6
        seeds.append(s)
    for q1, q5 in ((0.6, 0.8), (-0.6, -0.8), (1.0, 1.2), (-1.0, -1.2)):
        s = hand.q.copy()
        s[0], s[4] = q1, q5
        seeds.append(s)
    best = None
    for seed in seeds:
        q, pe, re = ik.solve(pos, ik.matrix_to_quat_xyzw(rot), seed, base_pos=hand.base, iters=400)
        room = float(np.minimum(q - ik.LOWER, ik.UPPER - q).min())
        cost = (pe > 5e-4 or re > 5e-3, -room)
        if best is None or cost < best[1]:
            best = (q, cost)
    return best[0]



TOOL: dict = {}                          # where each hand's tool point actually is (updated every control step)
TOOLROT: dict = {}                       # ... and which way the hand actually points
PHASE: dict = {"name": "start"}
SAGS: dict = {}                          # each hand's sag corrector, for the trace

UP = np.array([0.0, 0.0, 1.0])
LOOSE, HELD, ALONG = np.ones(3), np.zeros(3), np.array([0.0, 1.0, 0.0])   # see ``Sag.free``
ACROSS = np.array([0.0, 1.0, 1.0])       # in an opening the stud is free across it, not in and out
IN_PLANE = np.array([1.0, 1.0, 0.0])     # sliding along the slot: not in height, where the slot's edge carries the stud
TIP = 0.013                              # the fingertips' ends are this far past the tool point
TIP_HALF = 0.0077                        # half the width of a fingertip
# -- on the stud: the hand is level, its fingers pointing at the door and closing along the door's face
S_CLOSE = float(os.environ.get("CHAIN_SCLOSE", "-1"))     # which way round the hand is (the sign of its closing axis)
PAD_IN = float(os.environ.get("CHAIN_PADIN", "0.0012"))   # the fingertips' ends are this far outside the disc's inner face
PAD_DOWN = float(os.environ.get("CHAIN_PADDOWN", "0.0015"))   # ... and their lower edges this far below the stud's axis
OPEN_W, PINCH_W = 0.024, float(os.environ.get("CHAIN_PINCH", "0.0"))   # pads apart on the way in; the command when closed on the 9 mm disc
OUT = float(os.environ.get("CHAIN_OUT", "0.007"))     # carried, the stud is this much further off the face than when seated
SETTLE = float(os.environ.get("CHAIN_SETTLE", "1.8"))   # seconds the hand waits on an opening's centre before going through
HEAD_UP = float(os.environ.get("CHAIN_HEADUP", "0.0012"))   # held, the stud points about 11 degrees up (as it hangs in the holder and in the
#                                          slot), so its head rides this far above its disc: openings are entered this much low
# -- on the bar pull: the hand points at the door and 40 degrees down
TILT = float(os.environ.get("CHAIN_TILT", "40"))
P_CLOSE = float(os.environ.get("CHAIN_PCLOSE", "-1"))
PULL_OPEN, PULL_GRIP = 0.040, 0.0085     # pads apart on the way to the 12 mm bar, and the command when closed on it
SWING = float(os.environ.get("CHAIN_SWING", "26"))    # degrees the hand swings the door open (the chain is taut near 28)
MID_L = (0.180, 0.280, 0.240)            # a point near the ready pose, well clear of the door
WAY = (-0.120, 0.090, 0.150)             # a point well in front of the door (from the frame's point) that the hand passes on
#                                          its way to and from the stud, so that it never swings through the door
GAIN, BIAS_MAX = 0.25, 0.025             # how fast, and how far, a hand corrects for its own sag
FINE = 0.10                              # ... and how fast while it waits on a spot (at 0.25 it hunts by a millimetre)
TURN_GAIN, TURN_MAX = 0.15, math.radians(8.0)   # ... and for pointing off the way it is told to


def _rotvec(rot) -> np.ndarray:
    """The rotation vector of a rotation matrix."""
    a = math.acos(float(np.clip((np.trace(rot) - 1.0) / 2.0, -1.0, 1.0)))
    if a < 1e-9:
        return np.zeros(3)
    return np.array([rot[2, 1] - rot[1, 2], rot[0, 2] - rot[2, 0], rot[1, 0] - rot[0, 1]]) * (a / (2.0 * math.sin(a)))


def _turn(vec) -> np.ndarray:
    """The rotation matrix of a rotation vector."""
    a = float(np.linalg.norm(vec))
    if a < 1e-12:
        return np.eye(3)
    k = np.asarray(vec, float) / a
    kx = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]])
    return np.eye(3) + math.sin(a) * kx + (1.0 - math.cos(a)) * (kx @ kx)


def _square(rot) -> np.ndarray:
    """The nearest rotation whose axes are the coordinate axes (the fixed turn between two ways of naming a frame)."""
    out = np.zeros((3, 3))
    m = np.abs(rot).copy()
    for _ in range(3):
        i, j = np.unravel_index(int(np.argmax(m)), m.shape)
        out[i, j] = math.copysign(1.0, rot[i, j])
        m[i, :] = -1.0
        m[:, j] = -1.0
    return out


class Sag:
    """Slowly offsets a hand's command by its measured error, so that its tool point ends up where it is wanted; and,
    while ``live``, turns the command by the hand's measured error in direction, so that it points as wanted."""

    def __init__(self, hand):
        self.hand, self.bias, self.want = hand, np.zeros(3), None
        self.gain = GAIN
        self.free = np.ones(3)                       # along which world axes the offset may go on growing: where the hand
        #                                              is held by what it grips, its error is not sag and must not wind up
        self.live, self.trim, self.want_rot, self.frame, self.off = True, np.zeros(3), None, None, 0.0

    def measured(self):
        """The hand's measured rotation, in the convention the commands use."""
        rot = TOOLROT.get(self.hand.name)
        if rot is None:
            return None
        if self.frame is None:                       # found once, while the arm rests at its ready pose
            self.frame = _square(rot.T @ self.hand.rot)
        return rot @ self.frame

    def to(self, pos, rot):
        if self.want is not None and self.hand.name in TOOL:
            self.bias = np.clip(self.bias + self.gain * self.free * (self.want - TOOL[self.hand.name]), -BIAS_MAX, BIAS_MAX)
        got = self.measured()
        if self.want_rot is not None and got is not None:
            err = _rotvec(self.want_rot @ got.T)
            self.off = math.degrees(float(np.linalg.norm(err)))
            if self.live:
                trim = self.trim + TURN_GAIN * err
                size = float(np.linalg.norm(trim))
                self.trim = trim if size <= TURN_MAX else trim * (TURN_MAX / size)
        self.want, self.want_rot = np.asarray(pos, float), rot
        self.hand._solve(self.want + self.bias, _turn(self.trim) @ rot)


def glide(sag, target, seconds: float, rot, rot_from=None):
    """Generator: take the hand's tool point in a straight line to ``target``, correcting for sag on the way. With
    ``rot_from`` the hand also turns from that rotation to ``rot``."""
    from yam_arena import ik

    start = sag.want if sag.want is not None else sag.hand.pos.copy()
    n = max(1, round(seconds * CONTROL_HZ))
    for k in range(1, n + 1):
        s = ik.smoothstep(k / n)
        r = rot if rot_from is None else ik.slerp_matrix(rot_from, rot, s)
        sag.to(start + s * (np.asarray(target, float) - start), r)
        yield


def settle(sag, target, rot, seconds: float | None = None):
    """Generator: wait on ``target`` while the hand's offset settles, gently, so that it does not hunt."""
    sag.gain = FINE
    yield from glide(sag, target, SETTLE if seconds is None else seconds, rot)
    sag.gain = GAIN


def go(sag, pos, rot, seconds: float):
    """Generator: swing the arm to a pose it is not yet near, by its joints, then settle on it."""
    yield from sag.hand.move_joints(best_ik(sag.hand, pos, rot), seconds)
    sag.want, sag.want_rot, sag.trim = None, None, np.zeros(3)      # a new attitude: start its corrections afresh
    yield from glide(sag, pos, 0.3, rot)



# -- where things are, from the layout ------------------------------------------------------------------------------
def aim(tilt: float) -> np.ndarray:
    t = math.radians(tilt)
    return np.array([math.cos(t), 0.0, -math.sin(t)])


def stud_rot() -> np.ndarray:
    """The hand on the stud: level, fingers pointing at the door, closing along the door's face."""
    return frame(aim(0.0), (0.0, S_CLOSE, 0.0))


def pull_rot(door_deg: float = 0.0) -> np.ndarray:
    """The hand on the bar pull: fingers pointing at the door and TILT degrees down, turned with the door."""
    return _rz(-math.radians(door_deg)) @ frame(aim(TILT), (0.0, P_CLOSE, 0.0))


def pinch_tool(stud_pos) -> np.ndarray:
    """The tool point that puts the fingertips' ends just outside the inner face of the disc of a stud whose origin is
    at ``stud_pos`` (its axis along x), with the disc at the fingertips' lower edges: the chain hangs clear below."""
    corner = np.asarray(stud_pos, float) + np.array([-PAD_IN, 0.0, -PAD_DOWN])
    return corner - TIP * aim(0.0) + TIP_HALF * UP


def pull_tool(T, door_deg: float) -> np.ndarray:
    """The hand's tool point on the bar pull's middle when the door stands ``door_deg`` open."""
    K = T.K
    pos, quat = K.door_pose(T.FRAME_POS, door_deg)
    return K.place(pos, quat, (-K.TH / 2 - K.PULL_OUT, -K.DW / 2 + K.PULL_IN, 0.0))


def seat(T, u: float, out: float = 0.0, low: float = 0.0) -> np.ndarray:
    """The stud's origin when it is in the slot ``u`` from the keyhole (door shut), ``out`` further off the face and
    ``low`` below the slot's centre line (at the keyhole it is the head that has to be on centre)."""
    K = T.K
    pos, quat = K.door_pose(T.FRAME_POS, 0.0)
    return K.stud_seat(pos, quat, u, K.STUD_D + out)[0] - np.array([0.0, 0.0, low])


def hole(T, out: float = 0.0, down: float = 0.0) -> np.ndarray:
    """The stud's origin when its head is through the middle of the holder's hole (aimed by its head), ``down`` lower,
    ``out`` further out."""
    K = T.K
    low = HEAD_UP if down == 0.0 else 0.0
    return T.FRAME_POS + K.HOLE + np.array([-(K.STUD_D + out), 0.0, -down - low])


def script(T, left, right, mode: str = "full", idle_s: float = 60.0):
    """The demo as a generator: one yield per control step. The left hand does everything; the right stays put."""
    if mode == "still":
        yield from wait(idle_s)
        return
    K = T.K
    ls = Sag(left)
    SAGS.update(left=ls)
    sr, pr = stud_rot(), pull_rot()
    back, pback = -aim(0.0), -aim(TILT)
    drop = K.PARK_DROP
    u_end = K.U_SLOT - K.NECK_D / 2 - 0.0005
    REST = (K.SW - K.NECK_D) / 2                       # in the slot the stud's neck rests on the lower edge
    rot0, q0 = left.rot.copy(), left.q.copy()                     # the ready pose
    mid = np.array([MID_L[0], MID_L[1], T.TOP + MID_L[2]])
    way = T.FRAME_POS + np.array(WAY)

    def home():
        """Back to the ready pose by way of a point well clear of the door."""
        yield from go(ls, mid, rot0, 2.0)
        yield from left.move_joints(q0, 1.2)

    first = [True]

    def take(at):
        """The hand comes in front of the door, then onto the stud at ``at`` along its fingers, and closes."""
        if first[0]:                                   # from the ready pose: draw back before turning to the door
            first[0] = False
            yield from glide(ls, mid, 1.2, rot0)
        yield from go(ls, way, sr, 2.0)
        yield from left.set_grip(gap(OPEN_W), 0.3)
        yield from glide(ls, pinch_tool(at) + 0.040 * back, 1.4, sr)
        yield from glide(ls, pinch_tool(at), 1.2, sr)
        yield from settle(ls, pinch_tool(at), sr)
        ls.free = HELD                                  # the stud is held by what it sits in
        yield from left.set_grip(gap(PINCH_W), 0.8)
        yield from wait(0.3)

    def let_go():
        yield from left.set_grip(gap(OPEN_W), 0.5)
        ls.free = LOOSE
        yield from glide(ls, ls.want + 0.040 * back, 0.9, sr)
        yield from glide(ls, way, 1.2, sr)

    # 1. Take the parked stud, lift it to the middle of the hole, draw it out.
    PHASE["name"] = "take"
    left.grip = right.grip = 1.0
    yield from take(hole(T, down=drop))
    PHASE["name"] = "unpark"
    yield from glide(ls, pinch_tool(hole(T)), 1.2, sr)
    ls.free = ACROSS                                   # in the hole the stud is free across it
    yield from settle(ls, pinch_tool(hole(T)), sr)                # until the hand is on the hole's centre
    ls.free = HELD
    yield from glide(ls, pinch_tool(hole(T, out=OUT)), 1.2, sr)
    # 2. To the keyhole, in, up to the slot's line, and along the slot.
    PHASE["name"] = "carry"
    ls.free = LOOSE
    yield from glide(ls, pinch_tool(seat(T, 0.0, OUT, HEAD_UP)), 2.4, sr)
    yield from settle(ls, pinch_tool(seat(T, 0.0, OUT, HEAD_UP)), sr)
    PHASE["name"] = "enter"
    ls.free = HELD
    yield from glide(ls, pinch_tool(seat(T, 0.0, 0.0, HEAD_UP)), 1.2, sr)
    yield from glide(ls, pinch_tool(seat(T, 0.0, 0.0, HEAD_UP)), 0.6, sr)
    key = np.array(TOOL.get("left", left.pos), float)           # where the hand finds itself with the head in the keyhole:
    #                                                             the way out, later, is through this same spot
    yield from glide(ls, pinch_tool(seat(T, 0.0)), 0.5, sr)       # the head is in: up to the slot's line
    PHASE["name"] = "slide"
    ls.free = ALONG                                    # in the slot the stud is free only along it
    yield from glide(ls, pinch_tool(seat(T, u_end)), 2.6, sr)
    yield from glide(ls, pinch_tool(seat(T, u_end)), 0.4, sr)
    if mode == "probe":
        yield from wait(1.0)
        return
    yield from let_go()
    if mode == "on":
        yield from home()
        yield from wait(2.0)
        return
    # 3. The door: open against the chain, and shut.
    if mode != "nopull":
        PHASE["name"] = "to pull"
        yield from go(ls, pull_tool(T, 0.0) + 0.050 * pback, pr, 2.2)
        PHASE["name"] = "pull"
        yield from left.set_grip(gap(PULL_OPEN), 0.3)
        yield from glide(ls, pull_tool(T, 0.0), 1.2, pr)
        yield from left.set_grip(gap(PULL_GRIP), 0.6)
        ls.live, ls.free = False, HELD                # the door's hinge leads the hand
        n = round(3.0 * CONTROL_HZ)
        for k in range(1, n + 1):
            a = SWING * (0.5 - 0.5 * math.cos(math.pi * k / n))
            ls.to(pull_tool(T, a), pull_rot(a))
            yield
        yield from wait(1.0)
        if mode == "open":
            yield from left.set_grip(gap(PULL_OPEN), 0.5)
            yield from wait(2.0)
            return
        PHASE["name"] = "push"
        for k in range(1, n + 1):
            a = SWING * (0.5 + 0.5 * math.cos(math.pi * k / n)) - 1.0 * (k / n)
            ls.to(pull_tool(T, a), pull_rot(a))
            yield
        yield from wait(0.5)
        yield from left.set_grip(gap(PULL_OPEN), 0.5)
        ls.live, ls.free = True, LOOSE
        PHASE["name"] = "from pull"
        yield from glide(ls, pull_tool(T, 0.0) + 0.050 * pback, 0.9, pr)
    # 4. Take the chain off and park it.
    PHASE["name"] = "retake"
    yield from take(seat(T, u_end, 0.0, REST))         # where the stud rests in the slot, as it rested in the holder
    ref = np.array(TOOL.get("left", left.pos), float)  # how far from the door the hand finds itself holding the seated stud
    PHASE["name"] = "slide back"
    # Along the slot the hand keeps that distance, by its own measure, so that it neither pulls nor pushes on the stud.
    ls.want = np.array([ref[0], ls.want[1], ls.want[2]])
    ls.free, ls.gain = IN_PLANE, FINE
    yield from glide(ls, np.array([ref[0], key[1], ls.want[2]]), 2.6, sr)
    # In the keyhole the stud is free: bring the hand, along the door and in height, to where it found itself when the
    # head went in.
    ls.free = LOOSE
    yield from settle(ls, np.array([ref[0], key[1], key[2]]), sr)
    ls.free = HELD
    PHASE["name"] = "out"
    yield from glide(ls, np.array([ref[0], key[1], key[2]]) + OUT * back, 1.2, sr)
    PHASE["name"] = "carry back"
    ls.free = LOOSE
    yield from glide(ls, pinch_tool(hole(T, out=OUT)), 2.4, sr)
    yield from settle(ls, pinch_tool(hole(T, out=OUT)), sr)
    if mode == "hang":
        yield from let_go()
        yield from home()
        yield from wait(2.0)
        return
    PHASE["name"] = "park"
    ls.free = HELD
    yield from glide(ls, pinch_tool(hole(T)), 1.2, sr)
    yield from glide(ls, pinch_tool(hole(T)), 0.5, sr)
    yield from glide(ls, pinch_tool(hole(T, down=drop)), 1.0, sr)
    yield from let_go()
    yield from home()
    yield from wait(3.0)


def _write_mp4(frames, path: Path) -> None:
    import imageio

    with imageio.get_writer(path, fps=CONTROL_HZ, codec="libx264", quality=8, macro_block_size=None,
                            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"]) as w:
        for f in frames:
            w.append_data(f)



def run(task_path: str, out_dir: str, max_steps: int = 2400, record: bool = True, window: bool = False,
        hold_s: float = 2.5, mode: str = "full", every: int = 5, cam: tuple = (320, 176)) -> dict:
    from inspect_robots import Scene
    from inspect_robots.types import Action
    from inspect_robots_yam.packing import pack
    from yam_arena import station
    from yam_arena.inspect_embodiment import yam_arena_embodiment

    task_path = str(Path(task_path).resolve())
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    emb = yam_arena_embodiment(task=task_path, object_jitter=0, control_hz=CONTROL_HZ, cam_width=cam[0],
                               cam_height=cam[1], headless=not window)
    T = emb.task.module
    obs = emb.reset(Scene(id="chain-demo", instruction=T.INSTRUCTION))
    left, right = Hand("left", station.BASES["left"]), Hand("right", station.BASES["right"])
    gen = script(T, left, right, mode, idle_s=max_steps / CONTROL_HZ)
    frames: dict[str, list] = {}
    trace = []

    def snap_frames(o) -> None:
        if record:
            for name, img in o.images.items():
                frames.setdefault(name, []).append(np.asarray(img))

    def stud() -> list:
        from yam_arena.scene import object_states   # importable only once the simulator has started

        st = object_states(emb._env, [T.STUD, T.LINKS[-1], T.LINKS[4]])
        s = st[T.STUD]
        ax = T.K._rotation(s.quat_xyzw)[:, 0]
        return ([round(1000 * float(v), 1) for v in s.pos - T.FRAME_POS] + [round(float(v), 2) for v in ax]
                + [round(1000 * float(st[T.LINKS[4]].pos[2] - T.TOP), 1)])

    def measure() -> None:
        from chainkit import finger_frames, finger_points

        TOOL["left"], TOOL["right"] = (np.asarray(p, float) for p in finger_points(emb._env))
        TOOLROT["left"], TOOLROT["right"] = finger_frames(emb._env)

    def hands() -> dict:
        from chainkit import _np

        out_ = {}
        for h in (left, right):
            robot = emb._env.unwrapped.scene[f"{h.name}_robot"]
            q, jn = _np(robot.data.joint_pos)[0], list(robot.joint_names)
            out_[h.name] = {"tool_mm": [round(1000 * float(v), 1) for v in TOOL[h.name] - T.FRAME_POS],
                            "want_mm": [round(1000 * float(v), 1) for v in h.pos - T.FRAME_POS],
                            "gap_mm": round(1000 * sum(abs(float(q[jn.index(j)])) for j in ("joint7", "joint8")), 1),
                            "off_deg": round(SAGS[h.name].off, 2) if h.name in SAGS else None}
        return out_

    snap_frames(obs)
    measure()
    start = {"task": T.report(None), "stud": stud()}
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
            trace.append({"step": steps, "phase": PHASE["name"], "score": info.get("score"), "task": T.report(None),
                          "hands": hands(), "stud": stud()})
        if steps % 20 == 0 and trace:
            t = trace[-1]
            print(f"step {steps} {t['phase']} score {t['score']} {t['task']} stud {t['stud']} L {t['hands']['left']} R {t['hands']['right']}", flush=True)
        if res.terminated:
            success = res.termination_reason == "success"
            break
        if ended is not None and steps - ended >= hold_s * CONTROL_HZ:
            break
    result = {"lot": T.LOT, "mode": mode,
              "task_score": 1.0 if success else float(info.get("score", 0.0) or 0.0),
              "success": success, "steps": steps, "script_steps": ended,
              "worst_ik": {h.name: {"mm": round(h.worst_mm, 2), "deg": round(h.worst_deg, 2)} for h in (left, right)},
              "start": start, "end": {"task": T.report(None), "stud": stud()}, "trace": trace}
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
    ap.add_argument("--max-steps", type=int, default=2400)
    ap.add_argument("--window", action="store_true", help="show the Isaac Sim window on the instance's desktop")
    ap.add_argument("--no-record", action="store_true")
    ap.add_argument("--mode", default="full", choices=("full", "probe", "on", "nopull", "open", "hang", "still"))
    ap.add_argument("--trace-every", type=int, default=5, help="steps between entries of the trace in result.json")
    ap.add_argument("--cam", default="320x176", help="recorded frame size, e.g. 640x352")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.task).resolve().parent))
    run(a.task, a.out, a.max_steps, record=not a.no_record, window=a.window, mode=a.mode, every=a.trace_every,
        cam=tuple(int(v) for v in a.cam.split("x")))
