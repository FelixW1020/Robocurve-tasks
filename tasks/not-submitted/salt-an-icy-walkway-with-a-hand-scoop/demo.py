"""Demo for the walkway-salting task, run in the yam_arena embodiment.

    python demo.py task.py out_dir [--window] [--max-steps 2400] [--no-record] [--mode full|half|dump|heavy|hold|turf|still]

1. The left hand slides in from the side onto the scoop's handle where it overhangs the bricks, one finger above it
   and one below, and closes. The hand is in line with the scoop, like a forearm behind a trowel.
2. It lifts the scoop, tips it a little lip-down (less than the angle at which the grains would slide by
   themselves), and carries the lip along the far row and back along the near row of the left stone, shaking the
   scoop along its length all the while. The shaking walks the grains to the lip, where they drop off a few at a time.
3. It levels the scoop, lays it back on the bricks, lets go and draws aside.
4. The right hand does the same over the right stone, and puts the scoop back.

Controls: ``--mode half`` stops after the left hand's stone. ``--mode dump`` tips the scoop right down over one
square. ``--mode heavy`` goes over each stone twice as long. ``--mode hold`` is the full demo, but the right hand
keeps the scoop in the air at the end. ``--mode turf`` carries the far row's lip too far out. ``--mode still`` keeps
both arms still.

The script is open loop: the path and the shaking were tuned by trial in this simulator for these two layouts, and
it never looks at the walk. Every target comes from the layout constants in the task file and the sizes in
``saltkit.py``. The only feedback is each hand's own measured position (the robot's proprioception), used to correct
for the arm's sag. The demo never reads the state of the scoop or of a grain. A real trial needs the walk watched.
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
GRIP_BACK = 0.015                        # the tool point is this far behind the middle of the handle
OPEN, SHUT = 0.036, float(os.environ.get("SALT_SHUT", "0.006"))   # pads apart on the way in; the command when closed on the 14 mm handle (0: as hard as the gripper closes)
SIDE = 0.070                             # the hand comes in from this far to its own side
LIFT = 0.030                             # the scoop is lifted this far off the bricks before it is carried
DROP = 0.090                             # the lip is carried this far above the walk
LIVE = os.environ.get("SALT_LIVE", "1") != "0"    # correct the hand's pointing from its own measured rotation while it carries the scoop
ROW_FAR, ROW_NEAR = 0.300, 0.100         # the lip's two passes, from the walk's near edge
Y_IN, Y_OUT = 0.040, 0.370               # ... from the walk's middle outward
PARK = (0.200, 0.400, 0.260)             # where a hand waits (y is to its own side)
GAIN, BIAS_MAX = 0.25, 0.025             # how fast, and how far, a hand corrects for its own sag
TURN_GAIN, TURN_MAX = 0.15, math.radians(8.0)   # ... and for pointing off the way it is told to

# The scatter over one stone, as a comma-separated plan:
#   A<mm>:<period s>     shake the scoop this far each way along its length, at this period
#   P<deg>:<s>           tip the lip down to this many degrees
#   M<x cm>:<y cm>:<s>   carry the lip to this point (x from the walk's near edge, y outward from its middle)
#   W<s>                 hold still (the shaking goes on)
#   S<mm>:<period s>:<n> shake the scoop n times where it is, this far each way along its length
PLAN = {"A": "A8:0.3,M30:4:1.0,P12:0.6,M30:37:5.0,M10:37:2.0,M10:4:5.0,A0:0.3,P0:1.5",
        "B": "A8:0.3,M30:4:1.0,P12:0.6,M30:37:5.0,M10:37:2.0,M10:4:5.0,A0:0.3,P0:1.5"}
CONTROL = {"dump": "M20:20:1.5,P40:1.0,W2.0,P0:1.0",
           "heavy": "A8:0.3,M30:4:1.0,P12:0.6,M30:37:10.0,M10:37:2.0,M10:4:10.0,A0:0.3,P0:1.5",
           "turf": "A8:0.3,M41:4:1.0,P12:0.6,M41:37:5.0,M10:37:2.0,M10:4:5.0,A0:0.3,P0:1.5"}


def plan_for(T, mode: str, side: str) -> str:
    return os.environ.get(f"SALT_PLAN_{side[0].upper()}") or os.environ.get("SALT_PLAN") or CONTROL.get(mode) or PLAN[T.LOT]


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
            self.bias = np.clip(self.bias + GAIN * (self.want - TOOL[self.hand.name]), -BIAS_MAX, BIAS_MAX)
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


def go(sag, pos, rot, seconds: float):
    """Generator: swing the arm to a pose it is not yet near, by its joints, then settle on it."""
    yield from sag.hand.move_joints(best_ik(sag.hand, pos, rot), seconds)
    sag.want = None
    yield from glide(sag, pos, 0.3, rot)



# -- where things are, from the layout ------------------------------------------------------------------------------
def scoop_tool(T, lip, pitch: float = 0.0, yaw: float = 0.0, along: float = 0.0, s: float = 1.0) -> tuple:
    """Tool position and rotation that hold the scoop with its lip at ``lip`` (the top of the floor's front edge),
    tipped ``pitch`` degrees lip-down and turned ``yaw`` degrees to the left, moved ``along`` its own length. ``s`` is
    +1 for the left hand and -1 for the right, which holds the handle the other way up so that the two arms mirror
    each other."""
    K = T.K
    p, w = math.radians(pitch), math.radians(yaw)
    d = np.array([math.cos(w) * math.cos(p), math.sin(w) * math.cos(p), -math.sin(p)])
    side = np.array([-math.sin(w), math.cos(w), 0.0])
    up = np.cross(d, side)
    origin = np.asarray(lip, float) - (K.LIP_X * d + (-K.AXIS_UP + K.WALL) * up)
    return origin + (along - GRIP_BACK) * d, frame(d, -s * up)


def rest_lip(T) -> np.ndarray:
    """Where the lip is when the scoop lies on the bricks."""
    K = T.K
    pos, _ = T.scoop_start()
    return np.array([pos[0] + K.LIP_X, pos[1], pos[2] - K.AXIS_UP + K.WALL])


def walk_point(T, s: float, x: float, y: float) -> np.ndarray:
    """A lip target over the walk: x from its near edge, y outward from its middle on the hand's own side."""
    return np.array([T.X0 + x, T.Y0 + s * y, T.TOP + T.STONE_T + DROP])


def scatter(T, sag, s: float, plan: str, start_lip):
    """Generator: carry out a scatter plan (see PLAN) with the hand's sag corrector ``sag``."""
    lip, pitch, amp, period, k = np.asarray(start_lip, float).copy(), 0.0, 0.0, 0.3, 0

    def put(lip_now, pitch_now):
        nonlocal k
        k += 1
        n = max(2, round(period * CONTROL_HZ))
        sag.to(*scoop_tool(T, lip_now, pitch_now, along=amp * math.sin(2 * math.pi * k / n), s=s))

    for token in [t for t in plan.split(",") if t]:
        kind, nums = token[0], [float(v) for v in token[1:].split(":")]
        PHASE["name"] = f"scatter {token}"
        if kind == "A":
            amp, period = 0.001 * nums[0], nums[1]
        elif kind == "P":
            p0, n = pitch, max(1, round(nums[1] * CONTROL_HZ))
            for j in range(1, n + 1):
                pitch = p0 + (0.5 - 0.5 * math.cos(math.pi * j / n)) * (nums[0] - p0)
                put(lip, pitch)
                yield
        elif kind == "M":
            l0, l1 = lip.copy(), walk_point(T, s, 0.01 * nums[0], 0.01 * nums[1])
            n = max(1, round(nums[2] * CONTROL_HZ))
            for j in range(1, n + 1):
                lip = l0 + (0.5 - 0.5 * math.cos(math.pi * j / n)) * (l1 - l0)
                put(lip, pitch)
                yield
        elif kind == "W":
            for _ in range(max(1, round(nums[0] * CONTROL_HZ))):
                put(lip, pitch)
                yield
        elif kind == "S":
            n = max(2, round(nums[1] * CONTROL_HZ))
            for j in range(1, int(nums[2]) * n + 1):
                sag.to(*scoop_tool(T, lip, pitch, along=0.001 * nums[0] * math.sin(2 * math.pi * j / n), s=s))
                yield


def one_hand(T, hand, sag, s: float, mode: str, keep: bool = False):
    """Generator: this hand takes the scoop off the bricks, salts its own stone, and puts the scoop back (or, with
    ``keep``, stays holding it above the bricks)."""
    side = hand.name
    rest = rest_lip(T)
    at, rot = scoop_tool(T, rest, s=s)
    aside = at + np.array([0.0, s * SIDE, 0.0])
    PHASE["name"] = f"{side} take"
    hand.grip = 1.0
    yield from go(sag, aside + 0.060 * UP, rot, 2.2)
    yield from hand.set_grip(gap(OPEN), 0.3)
    yield from glide(sag, aside, 0.8, rot)
    yield from glide(sag, at, 1.2, rot)
    yield from glide(sag, at, 0.4, rot)
    sag.live = False                               # while the fingers close on the handle the hand is not free to turn
    yield from hand.set_grip(gap(SHUT), 0.6)
    PHASE["name"] = f"{side} lift"
    up_lip = rest + LIFT * UP
    yield from glide(sag, scoop_tool(T, up_lip, s=s)[0], 0.8, rot)
    sag.live = LIVE                                # in the air again: the hand corrects its own pointing, so the tip is as told
    yield from scatter(T, sag, s, plan_for(T, mode, side), up_lip)
    sag.live = False
    PHASE["name"] = f"{side} back"
    sag.want = None
    yield from glide(sag, scoop_tool(T, up_lip, s=s)[0], 1.6, rot)
    if keep:
        return
    yield from glide(sag, at + 0.002 * UP, 1.0, rot)
    yield from glide(sag, at + 0.002 * UP, 0.4, rot)
    yield from hand.set_grip(gap(OPEN), 0.5)
    yield from glide(sag, aside, 1.0, rot)
    sag.live = True
    yield from glide(sag, aside + 0.060 * UP, 0.6, rot)
    yield from go(sag, np.array([PARK[0], T.Y0 + s * PARK[1], T.TOP + PARK[2]]), rot, 1.8)


def script(T, left, right, mode: str = "full", idle_s: float = 60.0):
    """The demo as a generator: one yield per control step."""
    if mode == "still":
        yield from wait(idle_s)
        return
    ls, rs = Sag(left), Sag(right)
    SAGS.update(left=ls, right=rs)
    yield from one_hand(T, left, ls, 1.0, mode)
    if mode not in ("half", "dump"):
        yield from one_hand(T, right, rs, -1.0, mode, keep=(mode == "hold"))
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
    obs = emb.reset(Scene(id="salt-demo", instruction=T.INSTRUCTION))
    left, right = Hand("left", station.BASES["left"]), Hand("right", station.BASES["right"])
    gen = script(T, left, right, mode, idle_s=max_steps / CONTROL_HZ)
    frames: dict[str, list] = {}
    trace = []

    def snap_frames(o) -> None:
        if record:
            for name, img in o.images.items():
                frames.setdefault(name, []).append(np.asarray(img))

    def box() -> list:
        return list(T.report(None)["scoop_mm_pitch_yaw"])

    def measure() -> None:
        from saltkit import finger_frames, finger_points

        TOOL["left"], TOOL["right"] = (np.asarray(p, float) for p in finger_points(emb._env))
        TOOLROT["left"], TOOLROT["right"] = finger_frames(emb._env)

    def hands() -> dict:
        from saltkit import _np

        out_ = {}
        for h in (left, right):
            robot = emb._env.unwrapped.scene[f"{h.name}_robot"]
            q, jn = _np(robot.data.joint_pos)[0], list(robot.joint_names)
            out_[h.name] = {"tool_mm": [round(1000 * float(v), 1) for v in TOOL[h.name] - [0.0, 0.0, T.TOP]],
                            "want_mm": [round(1000 * float(v), 1) for v in h.pos - [0.0, 0.0, T.TOP]],
                            "gap_mm": round(1000 * sum(abs(float(q[jn.index(j)])) for j in ("joint7", "joint8")), 1),
                            "off_deg": round(SAGS[h.name].off, 2) if h.name in SAGS else None}
        return out_

    snap_frames(obs)
    measure()
    start = {"task": T.report(None), "box": box()}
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
                          "hands": hands(), "box": box()})
        if steps % 40 == 0 and trace:
            t = trace[-1]
            print(f"step {steps} {t['phase']} score {t['score']} {t['task']} box {t['box']} L {t['hands']['left']} R {t['hands']['right']}", flush=True)
        if res.terminated:
            success = res.termination_reason == "success"
            break
        if ended is not None and steps - ended >= hold_s * CONTROL_HZ:
            break
    result = {"lot": T.LOT, "mode": mode, "plan": "" if mode == "still" else plan_for(T, mode, "left"),
              "task_score": 1.0 if success else float(info.get("score", 0.0) or 0.0),
              "success": success, "steps": steps, "script_steps": ended,
              "worst_ik": {h.name: {"mm": round(h.worst_mm, 2), "deg": round(h.worst_deg, 2)} for h in (left, right)},
              "start": start, "end": {"task": T.report(None), "box": box()}, "trace": trace}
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
    ap.add_argument("--mode", default="full", choices=("full", "half", "dump", "heavy", "hold", "turf", "still"))
    ap.add_argument("--trace-every", type=int, default=5, help="steps between entries of the trace in result.json")
    ap.add_argument("--cam", default="320x176", help="recorded frame size, e.g. 640x352")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.task).resolve().parent))
    run(a.task, a.out, a.max_steps, record=not a.no_record, window=a.window, mode=a.mode, every=a.trace_every,
        cam=tuple(int(v) for v in a.cam.split("x")))