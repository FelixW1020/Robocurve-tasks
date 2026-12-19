"""Demo for the card-case task, run in the yam_arena embodiment.

    python demo.py task.py out_dir [--mode full|still|nohold|fast|open|short] [--max-steps N] [--cam 640x352]

What the hands do, in order:

1. Backstop. The left hand, leaning out to its own side with its fingers closed, stands just behind the case's far
   end and stays there.
2. Push. The right hand, pointing straight down with its fingers closed, comes down behind the deck with its
   fingertips 1 mm above the strip and pushes the deck along the strip and off its end. The cards tip over the end
   wall of the case's base and slide down into it until they meet its far end; the hand comes down to just above the
   end wall and pushes on until the cards' rear ends are past the wall and drop in.
3. Lid. The right hand goes round behind the standing lid and pushes it over; the lid falls onto its catch. The hand
   then presses the lid's free edge down until the catch is past.
4. Both hands move away.

The script is open loop. Every target comes from the layout constants in the task file and the sizes in ``casekit.py``.
The only feedback is each hand's own measured position (the robot's proprioception), used to correct for the arm's sag.
The demo never reads the state of a card or of the case.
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
GAPS: dict = {}                          # each hand's own measured finger gap (m)
PHASE: dict = {"name": "start"}
SAGS: dict = {}

UP = np.array([0.0, 0.0, 1.0])
TIP = 0.013                              # the fingertips' ends are this far past the tool point
GAIN, BIAS_MAX = 0.25, 0.025             # how fast, and how far, a hand corrects for its own sag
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
    """Slowly offsets a hand's command by its measured error, so that its tool point ends up where it is wanted, and
    turns the command by the hand's measured error in direction. While ``press`` is set the correction in height is
    frozen: the hand is then commanded a fixed distance into what it presses on, which sets how hard it presses."""

    def __init__(self, hand):
        self.hand, self.bias, self.want = hand, np.zeros(3), None
        self.live, self.trim, self.want_rot, self.frame, self.off = True, np.zeros(3), None, None, 0.0
        self.press = False
        self.freeze = False                       # in contact: keep the correction as it is

    def measured(self):
        rot = TOOLROT.get(self.hand.name)
        if rot is None:
            return None
        if self.frame is None:                       # found once, while the arm rests at its ready pose
            self.frame = _square(rot.T @ self.hand.rot)
        return rot @ self.frame

    def to(self, pos, rot):
        if self.want is not None and self.hand.name in TOOL:
            step = GAIN * (self.want - TOOL[self.hand.name])
            if self.press:
                step[2] = 0.0
            if self.freeze:
                step[:] = 0.0
            self.bias = np.clip(self.bias + step, -BIAS_MAX, BIAS_MAX)
        got = self.measured()
        if self.want_rot is not None and got is not None:
            err = _rotvec(self.want_rot @ got.T)
            self.off = math.degrees(float(np.linalg.norm(err)))
            if self.live and not self.press and not self.freeze:
                trim = self.trim + TURN_GAIN * err
                size = float(np.linalg.norm(trim))
                self.trim = trim if size <= TURN_MAX else trim * (TURN_MAX / size)
        self.want, self.want_rot = np.asarray(pos, float), rot
        self.hand._solve(self.want + self.bias, _turn(self.trim) @ rot)


def glide(sag, target, seconds: float, rot, grip: float | None = None):
    """Generator: take the hand's tool point in a straight line to ``target``, correcting for sag on the way; with
    ``grip``, open or close to it on the way."""
    from yam_arena import ik

    start = sag.want if sag.want is not None else sag.hand.pos.copy()
    g0 = sag.hand.grip
    n = max(1, round(seconds * CONTROL_HZ))
    for k in range(1, n + 1):
        s = ik.smoothstep(k / n)
        if grip is not None:
            sag.hand.grip = g0 + s * (grip - g0)
        sag.to(start + s * (np.asarray(target, float) - start), rot)
        yield


def stay(sag, seconds: float, grip: float | None = None):
    """Generator: hold the hand where it is told to be; with ``grip``, open or close to it meanwhile."""
    yield from glide(sag, sag.want, seconds, sag.want_rot, grip)


def go(sag, pos, rot, seconds: float, grip: float = 0.0):
    """Generator: swing the arm to a pose it is not yet near, by its joints, then settle on it."""
    yield from sag.hand.move_joints(best_ik(sag.hand, pos, rot), seconds, grip=grip)
    sag.want, sag.bias, sag.trim = None, np.zeros(3), np.zeros(3)
    yield from glide(sag, pos, 0.5, rot)




# -- hands ---------------------------------------------------------------------------------------------------------------
def down_rot(closing=(0.0, -1.0, 0.0)) -> np.ndarray:
    """A hand pointing straight down, its fingers closing along ``closing``."""
    return frame((0.0, 0.0, -1.0), closing)


def side_rot(name: str, roll: float) -> np.ndarray:
    """A hand leaning ``roll`` degrees out to its own side, its fingers closing along x."""
    s = 1.0 if name == "left" else -1.0
    r = math.radians(roll)
    return frame((0.0, -s * math.sin(r), -math.cos(r)), (-s, 0.0, 0.0))


def tool_at(tip, rot) -> np.ndarray:
    """The tool point that puts the middle of the fingertips' end at ``tip``."""
    return np.asarray(tip, float) - TIP * rot[:, 2]


EDGE = float(os.environ.get("CASE_EDGE", "0.0077"))        # a fingertip's leading edge is this far ahead of its middle (half its width)
PUSH_GAP = float(os.environ.get("CASE_PUSH_GAP", "0.052"))  # the pushing hand's fingers are this far apart: one each side of the strip
PUSH_V = float(os.environ.get("CASE_PUSH_V", "0.030"))     # m/s
PUSH_Y = float(os.environ.get("CASE_PUSH_Y", "0.0"))       # controls: the push this far off the deck's middle line
PAST = float(os.environ.get("CASE_PAST", "0.0015"))        # the push ends with the fingertips' leading edge this far past the inside of the base's end wall
SHORT = float(os.environ.get("CASE_SHORT", "0.006"))       # control: the push ends this far short
STOP_Y = float(os.environ.get("CASE_STOP_Y", "0.020"))     # the backstop hand stands this far left of the case's middle
STOP_ROLL = float(os.environ.get("CASE_STOP_ROLL", "50"))
STOP_BACK = float(os.environ.get("CASE_STOP_BACK", "0.0075"))   # ... its middle this far behind the case's end
LID_Z = float(os.environ.get("CASE_LID_Z", "0.058"))       # the height at which the lid is pushed over
PRESS = float(os.environ.get("CASE_PRESS", "0.001"))       # the press on the shut lid goes this far below its top
PRESS_Y = float(os.environ.get("CASE_PRESS_Y", "0.022"))   # ... this far left of the case's middle (toward the lid's free edge)


def script(T, left, right, mode: str = "full", idle_s: float = 60.0, phases=None):
    """The demo as a generator: one yield per control step."""
    if mode == "still":
        yield from wait(idle_s)
        return
    K = T.K
    ls, rs = Sag(left), Sag(right)
    SAGS.update(left=ls, right=rs)
    Tb = T.TABLE
    px, py = T.PILE_XY
    bx, by = T.BOX_XY
    plan = list(phases or {"full": ["stop", "push", "lid", "press"],
                           "nohold": ["push"],                 # control: the case not held
                           "fast": ["stop", "push"],           # control: pushed five times as fast, 12 mm off centre
                           "short": ["stop", "push", "lid", "press"],   # control: the push stopped short, then the lid shut on the deck
                           "open": ["stop", "push"],           # control: cards in, lid left open
                           }[mode])
    speed = PUSH_V * (5.0 if mode == "fast" else 1.0)
    off_y = PUSH_Y + (0.012 if mode == "fast" else 0.0)
    past = PAST - (SHORT if mode == "short" else 0.0)
    vr = down_rot()
    park_r = tool_at((0.16, -0.20, Tb + 0.12), vr)
    park_l = tool_at((0.30, 0.22, Tb + 0.12), vr)
    PHASE["name"] = "ready"
    left.grip = right.grip = 1.0
    yield from both(go(ls, park_l, vr, 1.6, grip=1.0), go(rs, park_r, vr, 1.6, grip=1.0))

    # -- 1. a backstop behind the case --------------------------------------------------------------------------------
    sl = side_rot("left", STOP_ROLL)
    stop_tip = np.array([bx + K.CASE_L + STOP_BACK, by + STOP_Y, Tb + 0.008])

    def stop():
        PHASE["name"] = "stop in"
        yield from go(ls, tool_at(stop_tip + [0.015, 0.0, 0.050], sl), sl, 1.6, grip=0.0)
        yield from glide(ls, tool_at(stop_tip + [0.015, 0.0, 0.0], sl), 0.9, sl)
        yield from glide(ls, tool_at(stop_tip, sl), 0.6, sl)
        yield from stay(ls, 1.0)
        ls.freeze = True

    # -- 2. push the deck off the strip into the base -------------------------------------------------------------------
    rear = px - K.CARD_L / 2 - T.SPREAD[0]
    wall_in = bx + K.CASE_T                                   # the inside of the base's near end wall
    z_strip, z_low = T.TOP + float(os.environ.get("CASE_ZS", "-0.0002")), Tb + K.BASE_H + 0.0010   # the fingertips' ends just below the deck's bottom card; then just above the base's end wall

    def push():
        PHASE["name"] = "push in"
        y = py + off_y
        x0 = rear - 0.012 - EDGE
        yield from go(rs, tool_at((x0, y, Tb + 0.090), vr), vr, 1.4, grip=gap(PUSH_GAP))
        yield from glide(rs, tool_at((x0, y, z_strip), vr), 1.0, vr)
        yield from stay(rs, 1.2)
        rs.freeze = True
        PHASE["name"] = "push strip"
        x1 = T.STRIP_X[1] - 0.002 - EDGE                      # the fingertips' leading edge 2 mm short of the strip's end
        yield from glide(rs, tool_at((x1, y, z_strip), vr), (x1 - x0) / speed, vr)
        PHASE["name"] = "push drop"
        yield from glide(rs, tool_at((x1 - 0.004, y, z_strip), vr), 0.3, vr)
        yield from glide(rs, tool_at((x1 - 0.004, y, z_low), vr), 0.5, vr)
        PHASE["name"] = "push home"
        x2 = wall_in + past - EDGE
        yield from glide(rs, tool_at((x2, y, z_low), vr), max(0.4, (x2 - x1 + 0.004) / min(speed, PUSH_V)), vr)
        yield from stay(rs, 0.6)
        PHASE["name"] = "push out"
        yield from glide(rs, tool_at((x2 - 0.004, y, Tb + 0.110), vr), 1.0, vr)
        rs.freeze = False

    # -- 3. push the lid over ---------------------------------------------------------------------------------------------
    lr = down_rot((1.0, 0.0, 0.0))                            # fingers closed, their edges facing left and right
    hinge = np.array([by - K.CASE_W / 2, Tb + K.BASE_H])      # the hinge line's y and z
    xm = bx + K.CASE_L / 2

    def lid():
        PHASE["name"] = "lid in"
        a = math.radians(K.LID_START)
        r = LID_Z - K.BASE_H                                  # how far up the lid the push is, from the hinge
        y_face = hinge[0] + r / math.tan(a) - (K.CASE_H - K.BASE_H) / math.sin(a) if abs(math.cos(a)) > 1e-6 else hinge[0]
        y0 = y_face - EDGE - 0.012                            # behind the lid's outer face (its top, now facing right), clear of it
        yield from go(rs, tool_at((xm, y0, Tb + LID_Z + 0.050), lr), lr, 1.8, grip=0.0)
        yield from glide(rs, tool_at((xm, y0, Tb + LID_Z), lr), 0.9, lr)
        yield from stay(rs, 0.6)
        rs.freeze = True
        PHASE["name"] = "lid over"
        y1 = hinge[0] - (K.CASE_H - K.BASE_H) - EDGE + 0.004   # until the lid stands 4 mm past upright
        yield from glide(rs, tool_at((xm, y1, Tb + LID_Z), lr), 1.8, lr)
        yield from stay(rs, 0.4)
        yield from glide(rs, tool_at((xm, y1 - 0.010, Tb + LID_Z + 0.050), lr), 0.8, lr)
        rs.freeze = False
        yield from stay(rs, 0.8)                              # the lid falls onto its catch

    def press():
        PHASE["name"] = "press in"
        top = Tb + K.CASE_H
        yield from glide(rs, tool_at((xm, by + PRESS_Y, top + 0.040), lr), 1.0, lr)
        yield from glide(rs, tool_at((xm, by + PRESS_Y, top + 0.012), lr), 0.6, lr)
        yield from stay(rs, 0.6)
        rs.freeze = True
        PHASE["name"] = "press"
        yield from glide(rs, tool_at((xm, by + PRESS_Y, top - PRESS), lr), 1.2, lr)
        yield from stay(rs, 0.5)
        yield from glide(rs, tool_at((xm, by + PRESS_Y, top + 0.050), lr), 0.8, lr)
        rs.freeze = False

    steps = {"stop": stop, "push": push, "lid": lid, "press": press}
    for name in plan:
        yield from steps[name]()
    PHASE["name"] = "away"
    ends = [go(rs, park_r, vr, 1.4, grip=1.0)]
    if ls.freeze:
        ls.freeze = False
        ends.append(glide(ls, tool_at(stop_tip + [0.020, 0.0, 0.070], sl), 0.9, sl))
    yield from both(*ends)
    if "stop" in plan:
        yield from go(ls, park_l, vr, 1.4, grip=1.0)
    yield from wait(3.0)


def _write_mp4(frames, path: Path) -> None:
    import imageio

    with imageio.get_writer(path, fps=CONTROL_HZ, codec="libx264", quality=8, macro_block_size=None,
                            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"]) as w:
        for f in frames:
            w.append_data(f)


def run(task_path: str, out_dir: str, max_steps: int = 2400, record: bool = True, window: bool = False,
        hold_s: float = 1.0, mode: str = "full", every: int = 5, cam: tuple = (320, 176), phases=None) -> dict:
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
    obs = emb.reset(Scene(id="case-demo", instruction=T.INSTRUCTION))
    left, right = Hand("left", station.BASES["left"]), Hand("right", station.BASES["right"])
    gen = script(T, left, right, mode, idle_s=max_steps / CONTROL_HZ, phases=phases)
    frames: dict[str, list] = {}
    trace = []

    def snap_frames(o) -> None:
        if record:
            for name, img in o.images.items():
                frames.setdefault(name, []).append(np.asarray(img))

    def cards() -> dict:
        """For the record only (never used by the script): where the pile is and how far its cards are out of line."""
        from yam_arena.scene import object_states   # importable only once the simulator has started

        st = object_states(emb._env, list(T.CARDS))
        p = np.array([st[n].pos for n in T.CARDS])
        yaw = [math.degrees(math.atan2(T.K._rotation(st[n].quat_xyzw)[1, 1], T.K._rotation(st[n].quat_xyzw)[0, 1])) for n in T.CARDS]
        return {"x_mm": [round(1000 * float(v), 1) for v in (p[:, 0].min(), p[:, 0].mean(), p[:, 0].max())],
                "y_mm": [round(1000 * float(v), 1) for v in (p[:, 1].min(), p[:, 1].mean(), p[:, 1].max())],
                "z_mm": [round(1000 * float(v - T.TABLE), 1) for v in (p[:, 2].min(), p[:, 2].max())],
                "yaw": [round(min(yaw), 1), round(max(yaw), 1)]}

    def measure() -> None:
        from casekit import finger_frames, finger_points

        TOOL["left"], TOOL["right"] = (np.asarray(p, float) for p in finger_points(emb._env))
        TOOLROT["left"], TOOLROT["right"] = finger_frames(emb._env)
        from casekit import _np as _n

        for h in ("left", "right"):                 # each hand's own finger gap (its two finger joints)
            robot = emb._env.unwrapped.scene[f"{h}_robot"]
            q, jn = _n(robot.data.joint_pos)[0], list(robot.joint_names)
            GAPS[h] = sum(abs(float(q[jn.index(j)])) for j in ("joint7", "joint8"))

    def hands() -> dict:
        from casekit import _np

        out_ = {}
        for h in (left, right):
            robot = emb._env.unwrapped.scene[f"{h.name}_robot"]
            q, jn = _np(robot.data.joint_pos)[0], list(robot.joint_names)
            out_[h.name] = {"tool_mm": [round(1000 * float(v), 1) for v in TOOL[h.name] - [0.0, 0.0, T.TABLE]],
                            "want_mm": [round(1000 * float(v), 1) for v in h.pos - [0.0, 0.0, T.TABLE]],
                            "gap_mm": round(1000 * sum(abs(float(q[jn.index(j)])) for j in ("joint7", "joint8")), 1),
                            "cmd_gap_mm": round(1000 * h.grip * FULL_OPEN, 1)}
        return out_

    snap_frames(obs)
    measure()
    start = {"task": T.report(None), "cards": cards()}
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
                          "hands": hands(), "cards": cards()})
        if steps % 20 == 0 and trace:
            t = trace[-1]
            print(f"step {steps} {t['phase']} score {t['score']} {t['task']} cards {t['cards']} L {t['hands']['left']} R {t['hands']['right']}", flush=True)
        if res.terminated:
            success = res.termination_reason == "success"
            break
        if ended is not None and steps - ended >= hold_s * CONTROL_HZ:
            break
    result = {"lot": T.LOT, "mode": mode, "phases": phases,
              "task_score": 1.0 if success else float(info.get("score", 0.0) or 0.0),
              "success": success, "steps": steps, "script_steps": ended,
              "worst_ik": {h.name: {"mm": round(h.worst_mm, 2), "deg": round(h.worst_deg, 2)} for h in (left, right)},
              "start": start, "end": {"task": T.report(None), "cards": cards()}, "trace": trace}
    if record:
        import imageio

        for name, fs in frames.items():
            _write_mp4(fs, out / f"demo_{name}.mp4")
        top = next((c for c in frames if "top" in c), next(iter(frames), None))
        if top:
            imageio.imwrite(out / "setup.png", frames[top][0])
    (out / "result.json").write_text(json.dumps(result, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(json.dumps({k: v for k, v in result.items() if k != "trace"}, default=str), flush=True)
    return result


MODES = ("full", "still", "nohold", "fast", "open", "short")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("task")
    ap.add_argument("out")
    ap.add_argument("--max-steps", type=int, default=2400)
    ap.add_argument("--window", action="store_true", help="show the Isaac Sim window on the instance's desktop")
    ap.add_argument("--no-record", action="store_true")
    ap.add_argument("--mode", default="full", choices=MODES)
    ap.add_argument("--phases", default="", help="probes: a comma-separated list of steps to run instead of the mode's")
    ap.add_argument("--trace-every", type=int, default=5, help="steps between entries of the trace in result.json")
    ap.add_argument("--cam", default="320x176", help="recorded frame size, e.g. 640x352")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.task).resolve().parent))
    run(a.task, a.out, a.max_steps, record=not a.no_record, window=a.window, mode=a.mode, every=a.trace_every,
        cam=tuple(int(v) for v in a.cam.split("x")), phases=[p for p in a.phases.split(",") if p] or None)
