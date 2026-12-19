"""Demo and test rigs for the temporary-fastener task, run in the yam_arena embodiment.

    python demo.py task.py out_dir [--window] [--max-steps 2400] [--no-record] [--mode full|one|loose|still|probe]

``--mode probe`` is a test rig, not a demo: the arms stay still, and a steady force is put on a fastener's plunger
(and the fastener is set over a hole) to exercise the fastener by itself.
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


# -- the test rig ------------------------------------------------------------------------------------------------------
PROBE_PUSH = 105.0                       # N on the plunger


def probe(T):
    """Arms still. Fastener 1, in its socket: press its plunger with three forces and let go. Fastener 2, if it
    starts pinned in its holes (CLECO_SEATED=f2): pull on its body with 20 N, then 80 N, then let go."""
    import clecokit as K

    f, g = T.FASTENERS
    PHASE["name"] = "rest"
    yield from wait(1.0)
    if os.environ.get("CLECO_PROBE") == "strip":      # press straight down on the loose strip
        for force in (10.0, 30.0, 60.0, 120.0, 0.0):
            PHASE["name"] = f"dn{force:.0f}"
            K.push(K.env(), T.UPPER, (0.0, 0.0, -force))
            yield from wait(1.0)
        return
    for force in (20.0, 40.0, 0.0, 80.0, 0.0):
        PHASE["name"] = f"pull{force:.0f}"
        K.push(K.env(), f"{g}_barrel", (0.0, 0.0, force))
        yield from wait(1.5)


# -- the right hand and the pliers ---------------------------------------------------------------------------------------
GRIP_D = 0.135                           # the fingers take the handles this far behind the pivot pin
PAD_HALF = 0.010                         # half the width of a fingertip pad along the handles
HOLD_IN = 0.006                          # held by the pliers' own spring: the pads this much closer than the open handles
SQUEEZE_TO = 0.0125                      # the plunger is pressed this far (m) ...
SQUEEZE_IN = float(os.environ.get("CLECO_IN", "0.016"))    # ... by commanding the pads this much closer than the handles then are
LIFT = 0.035                             # a fastener is carried with the pin this far above where it works
SHORT = 0.035                            # the jaws start this far short of a fastener or a hole
UNDER = 0.0010                           # the fork goes in this far below the flange
ABOVE = float(os.environ.get("CLECO_ABOVE", "0.0005"))     # the nose is lowered to this far above the strip (-: pressed on it)
PARK_R = (0.200, -0.250, 0.230)
STAND_VIEW = (-0.070, 0.230, 0.185)       # test rig: where the left hand looks at the stand from (from the stand's pin)
ORDER = ((0, 1), (1, 0))                 # (socket, hole pair): the far holes first, so the pliers never reach over a fastener


def hand_rot() -> np.ndarray:
    """The right hand level, pointing left, its fingers closing vertically."""
    return frame((0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def grip_geom(K, squeezed_deg: float) -> tuple:
    """Where the pads meet the handles GRIP_D behind the pin: (the middle between them above the pin, their gap)."""
    top = K.handle_face("fork", -GRIP_D - PAD_HALF, -GRIP_D + PAD_HALF, squeezed_deg)
    bottom = K.handle_face("pad", -GRIP_D - PAD_HALF, -GRIP_D + PAD_HALF, squeezed_deg)
    return (top + bottom) / 2, top - bottom


def tool_at(K, pin, squeezed_deg: float = 0.0) -> np.ndarray:
    """The hand's tool point for the pliers' pin at ``pin`` (world), the pliers on edge and pointing away."""
    mid, _ = grip_geom(K, squeezed_deg)
    return np.asarray(pin, float) + np.array([-GRIP_D, 0.0, mid])


def squeeze(K, sag, pin, rot, deg_from: float, deg_to: float, in_from: float, in_to: float, seconds: float):
    """Generator: squeeze (or ease) the handles from one angle to another with the fork lever kept where it is: the
    hand follows the middle of the handles, and the pads are commanded ``in`` closer than the handles are."""
    from yam_arena import ik

    n = max(1, round(seconds * CONTROL_HZ))
    for k in range(1, n + 1):
        u = ik.smoothstep(k / n)
        deg = deg_from + u * (deg_to - deg_from)
        _, width = grip_geom(K, deg)
        sag.hand.grip = gap(width - (in_from + u * (in_to - in_from)))
        sag.to(tool_at(K, pin, deg), rot)
        yield


def pin_for(T, point, z_off: float = 0.0, back: float = 0.0) -> np.ndarray:
    """The pliers' pin when a fastener they hold has its nose at ``point`` (world), ``z_off`` higher, ``back`` short."""
    K = T.K
    return np.array([point[0] - K.AXIS_X - back, point[1], point[2] + K.L_LOW - K.FORK_T / 2 + z_off])


def script(T, left, right, mode: str = "full", idle_s: float = 60.0):
    """The demo as a generator: one yield per control step."""
    if mode == "still":
        yield from wait(idle_s)
        return
    if mode == "probe":
        yield from probe(T)
        return
    K = T.K
    rs = Sag(right)
    SAGS.update(right=rs)
    if mode == "diag":                     # the left wrist camera watches the stand from the left
        ls = Sag(left)
        SAGS.update(left=ls)
        yield from go(ls, np.array([STAND_VIEW[0] + T.STAND_XY[0], STAND_VIEW[1] + T.STAND_XY[1], T.TOP + STAND_VIEW[2]]), frame((0.0, -1.0, 0.0), (1.0, 0.0, 0.0)), 2.0)
    rot = hand_rot()
    _, open_w = grip_geom(K, 0.0)
    held = gap(open_w - HOLD_IN)
    stand, _ = T.pliers_start()
    full = K.squeeze_for(SQUEEZE_TO)
    # 1. Take the pliers off their stand.
    PHASE["name"] = "take"
    right.grip = 1.0
    yield from go(rs, tool_at(K, stand) + [0.0, -0.090, 0.0], rot, 2.5)
    yield from glide(rs, tool_at(K, stand), 1.6, rot)
    yield from glide(rs, tool_at(K, stand), 0.4, rot)
    rs.live = False
    yield from right.set_grip(held, 0.8)
    if mode == "diag":                     # test rig: lift, carry to the side and back, hold
        yield from glide(rs, tool_at(K, stand + LIFT * UP), 2.0, rot)
        yield from wait(1.0)
        PHASE["name"] = "carry"
        yield from glide(rs, tool_at(K, stand + LIFT * UP + [0.02, -0.10, 0.0]), 2.4, rot)
        yield from wait(1.0)
        yield from glide(rs, tool_at(K, stand + LIFT * UP), 2.4, rot)
        yield from wait(2.0)
        return
    yield from glide(rs, tool_at(K, stand + LIFT * UP), 1.2, rot)
    todo = ORDER[:1] if mode == "one" else ORDER
    for n, (sk, hk) in enumerate(todo):
        nose = T.socket(sk)
        # 2. Slide the fork under the fastener's flange.
        PHASE["name"] = f"load{n}"
        pre = pin_for(T, nose, -UNDER, SHORT)
        yield from glide(rs, tool_at(K, pre + LIFT * UP), 2.4, rot)
        yield from glide(rs, tool_at(K, pre), 1.4, rot)
        yield from glide(rs, tool_at(K, pre), 0.4, rot)
        at = pin_for(T, nose, -UNDER)
        yield from glide(rs, tool_at(K, at), 1.6, rot)
        at = pin_for(T, nose)
        yield from glide(rs, tool_at(K, at), 0.4, rot)
        # 3. Squeeze: the prongs come out and close.
        PHASE["name"] = f"press{n}"
        yield from squeeze(K, rs, at, rot, 0.0, full, HOLD_IN, SQUEEZE_IN, 2.0)
        yield from wait(0.3)
        # 4. Carry it to its holes and lower it in.
        PHASE["name"] = f"carry{n}"
        yield from glide(rs, tool_at(K, at + LIFT * UP, full), 1.6, rot)
        top = T.hole(hk)
        over = pin_for(T, top, LIFT)
        yield from glide(rs, tool_at(K, over, full), 2.4, rot)
        yield from glide(rs, tool_at(K, over, full), 0.4, rot)
        PHASE["name"] = f"enter{n}"
        seat = pin_for(T, top, ABOVE)
        yield from glide(rs, tool_at(K, seat, full), 2.6, rot)
        yield from glide(rs, tool_at(K, seat, full), 0.4, rot)
        if mode == "loose" and n == 0:      # control: taken away again without letting go
            yield from glide(rs, tool_at(K, over, full), 1.6, rot)
            continue
        # 5. Let go: the spring draws the prongs back and they spread behind the strips.
        PHASE["name"] = f"let{n}"
        yield from squeeze(K, rs, seat, rot, full, 0.0, SQUEEZE_IN, HOLD_IN, 2.0)
        yield from wait(0.3)
        # 6. Draw the fork off the fastener.
        PHASE["name"] = f"off{n}"
        yield from glide(rs, tool_at(K, pin_for(T, top, -UNDER)), 0.4, rot)
        yield from glide(rs, tool_at(K, pin_for(T, top, -UNDER, SHORT + 0.010)), 1.6, rot)
        yield from glide(rs, tool_at(K, pin_for(T, top, LIFT, SHORT + 0.010)), 1.2, rot)
    # 7. Put the pliers back on their stand.
    PHASE["name"] = "back"
    yield from glide(rs, tool_at(K, stand + LIFT * UP), 2.4, rot)
    yield from glide(rs, tool_at(K, stand + 0.002 * UP), 1.6, rot)
    yield from glide(rs, tool_at(K, stand), 0.6, rot)
    yield from right.set_grip(1.0, 0.8)
    yield from glide(rs, tool_at(K, stand) + [0.0, -0.090, 0.0], 1.4, rot)
    PHASE["name"] = "leave"
    yield from glide(rs, tool_at(K, stand) + [-0.040, -0.120, 0.030], 1.6, rot)
    yield from wait(2.0)


PRINT_EVERY = int(os.environ.get('CLECO_PRINT', '40'))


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
    obs = emb.reset(Scene(id="fastener-demo", instruction=T.INSTRUCTION))
    left, right = Hand("left", station.BASES["left"]), Hand("right", station.BASES["right"])
    gen = script(T, left, right, mode, idle_s=max_steps / CONTROL_HZ)
    frames: dict[str, list] = {}
    trace = []

    def snap_frames(o) -> None:
        if record:
            for name, img in o.images.items():
                frames.setdefault(name, []).append(np.asarray(img))

    def measure() -> None:
        from clecokit import finger_frames, finger_points

        TOOL["left"], TOOL["right"] = (np.asarray(p, float) for p in finger_points(emb._env))
        TOOLROT["left"], TOOLROT["right"] = finger_frames(emb._env)

    def hands() -> dict:
        from clecokit import _np

        out_ = {}
        for h in (left, right):
            robot = emb._env.unwrapped.scene[f"{h.name}_robot"]
            q, jn = _np(robot.data.joint_pos)[0], list(robot.joint_names)
            out_[h.name] = {"tool_mm": [round(1000 * float(v), 1) for v in TOOL[h.name] - [0.0, 0.0, T.TOP]],
                            "want_mm": [round(1000 * float(v), 1) for v in h.pos - [0.0, 0.0, T.TOP]],
                            "gap_mm": round(1000 * sum(abs(float(q[jn.index(j)])) for j in ("joint7", "joint8")), 1),
                            "fingers_mm": [round(1000 * float(q[jn.index(j)]), 1) for j in ("joint7", "joint8")],
                            "off_deg": round(SAGS[h.name].off, 2) if h.name in SAGS else None}
        return out_

    snap_frames(obs)
    measure()
    start = {"task": T.report(None)}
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
                          "hands": hands()})
        if steps % PRINT_EVERY == 0 and trace:
            t = trace[-1]
            print(f"step {steps} {t['phase']} score {t['score']} {t['task']} L {t['hands']['left']} R {t['hands']['right']}", flush=True)
        if res.terminated:
            success = res.termination_reason == "success"
            break
        if ended is not None and steps - ended >= hold_s * CONTROL_HZ:
            break
    result = {"lot": T.LOT, "mode": mode,
              "task_score": 1.0 if success else float(info.get("score", 0.0) or 0.0),
              "success": success, "steps": steps, "script_steps": ended,
              "worst_ik": {h.name: {"mm": round(h.worst_mm, 2), "deg": round(h.worst_deg, 2)} for h in (left, right)},
              "start": start, "end": {"task": T.report(None)}, "trace": trace}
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
    ap.add_argument("--mode", default="full", choices=("full", "one", "loose", "still", "probe", "diag"))
    ap.add_argument("--trace-every", type=int, default=5, help="steps between entries of the trace in result.json")
    ap.add_argument("--cam", default="320x176", help="recorded frame size, e.g. 640x352")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.task).resolve().parent))
    run(a.task, a.out, a.max_steps, record=not a.no_record, window=a.window, mode=a.mode, every=a.trace_every,
        cam=tuple(int(v) for v in a.cam.split("x")))
