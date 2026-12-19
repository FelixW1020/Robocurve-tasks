"""Probe demo for the cable-tie scene (under construction).

    python demo.py task.py out_dir [--mode still|lift] [--max-steps N] [--no-record] [--cam WxH]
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
TIP = 0.013                        # the pads' tips reach this far past the tool point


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

    def follow(self, path, duration: float, rot=None):
        """Generator: follow ``path(s)`` (world tool point for s from 0 to 1) at a smooth pace."""
        from yam_arena import ik

        r = self.rot if rot is None else rot
        n = max(1, round(duration * CONTROL_HZ))
        for k in range(1, n + 1):
            self._solve(path(ik.smoothstep(k / n)), r)
            yield

    def track(self, pose, duration: float):
        """Generator: follow ``pose(s)`` -> (tool point, tool rotation) for s from 0 to 1 at a smooth pace."""
        from yam_arena import ik

        n = max(1, round(duration * CONTROL_HZ))
        for k in range(1, n + 1):
            pos, rot = pose(ik.smoothstep(k / n))
            self._solve(pos, rot)
            yield

    def set_grip(self, grip: float, duration: float = 0.5):
        yield from self.move(self.pos, duration, grip=grip)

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
    for q6 in (None, -1.57, 1.57):
        seed = hand.q.copy()
        if q6 is not None:
            seed[5] = q6
        q, pe, _ = ik.solve(pos, ik.matrix_to_quat_xyzw(rot), seed, base_pos=hand.base, iters=400)
        if best is None or pe < best[1]:
            best = (q, pe)
    return best[0]


HEAD_DEEP = 0.005                  # the head's middle is pinched this far up from the pads' tips
HEAD_OPEN = 0.016                  # finger gap coming down round the head
FINGER_T, PAD_W = 0.0039, 0.0154   # one fingertip's thickness, and its width
P = dict(tilt=25.0, clear=0.0015, phi0=30.0, phi1=250.0, orbit_s=9.0, s_head=0.080, head_up=0.002, bar_in=0.005,
         carry_up=0.04, hold_s=3.0, arm=0.05, stages=5, t_rel=20.0, past=0.008, to_tip_s=5.0)   # probe settings (--set key=value)


def go(hand, pos, rot, seconds: float, grip=None):
    """Swing in joint space to a pose."""
    q = best_ik(hand, pos, rot)
    yield from hand.move_joints(q, seconds, grip=grip)
    hand.pos, hand.rot = np.asarray(pos, float), rot


def head_hold(T, y: float, z: float, theta_deg: float) -> tuple:
    """Right-hand tool point and rotation holding the head with its middle at (y, z above the table) and its strap
    leaving it at ``theta`` (0 level to the left, 90 straight up)."""
    lean = math.radians(theta_deg + P["t_rel"])
    a = np.array([0.0, math.sin(lean), -math.cos(lean)])
    return np.array([T.TIE_X, y, T.TOP + z]) - (TIP - HEAD_DEEP) * a, frame(a, (1.0, 0.0, 0.0))


def head_path(T, start, goal):
    """Pose function taking the head from (y, z, theta) to (y, z, theta) in a straight line, x from the hand's own."""
    def pose(s, x0=[None]):
        y, z, th = (start[i] + s * (goal[i] - start[i]) for i in range(3))
        return head_hold(T, y, z, th)
    return pose


def pick_head(T, right):
    """The right hand comes down round the tie's overhanging head, leaning to its own side, and closes on its sides."""
    x, y = T.TIE_START
    z = T.PAD[2] + T.K.HEAD[2] / 2 + 0.0003
    pos, rot = head_hold(T, y, z, 0.0)
    pos[0] = x
    back = -rot[:, 2]
    yield from go(right, pos + 0.06 * back, rot, 2.0, grip=gap(HEAD_OPEN))
    yield from right.move(pos, 1.5)
    yield from right.set_grip(0.0, 1.0)
    yield from wait(0.5)


def bar_frame():
    t = math.radians(P["tilt"])
    return frame((math.cos(t), 0.0, -math.sin(t)), (0.0, -1.0, 0.0)), t


def bar_point(T, phi_deg: float, extra: float = 0.0) -> np.ndarray:
    """Tool point for the left hand's closed fingertips, ``bar_in`` from their tips, standing ``clear`` off a strap
    wrapped on the tube at angle ``phi`` round it (0 over its top, 90 on its left, 180 under it, 270 on its right)."""
    _, t = bar_frame()
    phi = math.radians(phi_deg)
    out = np.array([math.sin(phi), math.cos(phi)])
    reach = abs(out[0]) * FINGER_T + abs(out[1]) * (PAD_W / 2) * math.cos(t)       # the fingertips' own half size that way
    rho = T.TUBE_D / 2 + T.K.STRAP_T + P["clear"] + reach + extra
    back = TIP - P["bar_in"]
    return np.array([T.TIE_X - back * math.cos(t), rho * out[0], T.TOP + T.TUBE_Z + rho * out[1] + back * math.sin(t)])


def tail_line(T, phi_deg: float):
    """Where a strap wrapped to ``phi`` leaves the tube, and which way its free tail then points (y, z from the axis)."""
    phi = math.radians(phi_deg)
    r = T.TUBE_D / 2 + T.K.STRAP_T / 2
    return r * np.array([math.sin(phi), math.cos(phi)]), np.array([math.cos(phi), -math.sin(phi)])


def script(T, left, right, mode: str):
    if mode == "still":
        yield from wait(4.0)
        return
    yield from pick_head(T, right)
    x, y = T.TIE_START
    z = T.PAD[2] + T.K.HEAD[2] / 2
    top = T.TUBE_Z + T.TUBE_D / 2
    if mode == "torque":
        # hold the tie level in the air; the left hand's closed fingers press the strap down 'arm' from the head
        z0 = 0.13
        pos, rot_r = head_hold(T, y, z0, 0.0)
        pos[0] = x
        yield from right.move(pos, 2.0)
        rot, t = bar_frame()
        back = TIP - P["bar_in"]
        by = y + T.K.HEAD[0] / 2 + P["arm"]

        def bar(dz):
            return np.array([x - back * math.cos(t), by, T.TOP + z0 + T.K.STRAP_Z + 0.0085 + dz + back * math.sin(t)])

        yield from go(left, bar(0.03), rot, 2.5, grip=0.0)
        yield from left.move(bar(0.002), 1.0)
        for k in range(1, int(P["stages"]) + 1):
            yield from left.move(bar(-0.01 * k), 1.0)
            yield from wait(1.0)
        yield from left.move(bar(0.03), 1.5)
        yield from wait(1.0)
        return
    # carry the tie over the tube: up, across, then down until the strap lies just over the tube's top, the head
    # s_head to the right of the top
    up = top + P["carry_up"]
    pos, rot_r = head_hold(T, y, up, 0.0)
    pos[0] = x
    yield from right.move(pos, 2.0)
    head0 = (-(P["s_head"] + T.K.HEAD[0] / 2), top + P["head_up"] + T.K.HEAD[2] / 2, 0.0)
    pos, _ = head_hold(T, head0[0], up, 0.0)
    yield from right.move(pos, 2.5)
    yield from right.track(head_path(T, (head0[0], up, 0.0), head0), 2.0)
    yield from wait(0.5)
    if mode == "carry":
        yield from wait(2.0)
        return
    # the left hand's closed fingertips come down on the strap just left of the top and push it round under the tube
    rot, _ = bar_frame()
    yield from go(left, bar_point(T, P["phi0"], 0.03), rot, 2.5, grip=0.0)
    yield from left.move(bar_point(T, P["phi0"]), 1.5)
    yield from left.follow(lambda s: bar_point(T, P["phi0"] + s * (P["phi1"] - P["phi0"])), P["orbit_s"])
    yield from wait(1.0)
    if mode == "wrap":
        yield from wait(P["hold_s"])
        return
    # the right hand takes the head to just past where the tail's tip should be, its slot in line with the tail
    c, dvec = tail_line(T, P["phi1"])
    wrapped = (T.TUBE_D / 2 + T.K.STRAP_T / 2) * math.radians(P["phi1"])
    tail = T.K.STRAP_L - P["s_head"] - wrapped
    at = c + (tail + P["past"] + T.K.HEAD[2] / 2) * dvec
    goal = (float(at[0]), T.TUBE_Z + float(at[1]), 270.0 - P["phi1"])
    print("tail", round(1000 * tail, 1), "mm; head goes to", [round(1000 * v, 1) if i < 2 else v for i, v in enumerate(goal)], flush=True)
    yield from right.track(head_path(T, head0, goal), P["to_tip_s"])
    yield from wait(P["hold_s"])


def _write_mp4(frames, path: Path) -> None:
    import imageio

    with imageio.get_writer(path, fps=CONTROL_HZ, codec="libx264", quality=8, macro_block_size=None,
                            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"]) as w:
        for f in frames:
            w.append_data(f)


def run(task_path: str, out_dir: str, max_steps: int = 1200, record: bool = True, window: bool = False,
        hold_s: float = 1.0, mode: str = "still", every: int = 5, cam: tuple = (320, 176)) -> dict:
    from inspect_robots import Scene
    from inspect_robots.types import Action
    from inspect_robots_yam.packing import pack
    from yam_arena import station
    from yam_arena.inspect_embodiment import yam_arena_embodiment

    task_path = str(Path(task_path).resolve())
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    emb = yam_arena_embodiment(task=task_path, object_jitter=0, control_hz=CONTROL_HZ, cam_width=cam[0], cam_height=cam[1],
                               headless=not window)
    T = emb.task.module
    obs = emb.reset(Scene(id="tie-demo", instruction=T.INSTRUCTION))
    left, right = Hand("left", station.BASES["left"]), Hand("right", station.BASES["right"])
    gen = script(T, left, right, mode)
    frames: dict[str, list] = {}
    trace = []
    names = [o.name for o in T.OBJECTS]

    def snap(o) -> None:
        if record:
            for c, img in o.images.items():
                frames.setdefault(c, []).append(np.asarray(img))

    def states():
        from yam_arena.scene import object_states   # importable only once the simulator has started

        return object_states(emb._env, names)

    def hands() -> dict:
        from tiekit import _np, finger_points

        res = {}
        for n, p in zip(("left", "right"), finger_points(emb._env)):
            robot = emb._env.unwrapped.scene[f"{n}_robot"]
            q, jn = _np(robot.data.joint_pos)[0], list(robot.joint_names)
            res[n] = {"tool_cm": [round(100 * float(v), 2) for v in (p - [0.0, 0.0, T.TOP])],
                      "gap_mm": round(1000 * sum(abs(float(q[jn.index(j)])) for j in ("joint7", "joint8")), 1)}
        return res

    snap(obs)
    start = T.report(states())
    print("start", json.dumps(start), flush=True)
    steps, ended, success, info = 0, None, False, {}
    while steps < max_steps:
        try:
            next(gen)
        except StopIteration:
            ended = steps if ended is None else ended
        res = emb.step(Action(data=pack(left.cmd, right.cmd)))
        steps += 1
        info = res.info
        snap(res.observation)
        if steps % every == 0:
            trace.append({"step": steps, "score": info.get("score"), "task": T.report(states()), "hands": hands()})
        if steps % 20 == 0 and trace:
            t = trace[-1]
            print(f"step {steps} score {t['score']} {json.dumps(t['task'])} {json.dumps(t['hands'])}", flush=True)
        if res.terminated:
            success = res.termination_reason == "success"
            break
        if ended is not None and steps - ended >= hold_s * CONTROL_HZ:
            break
    result = {"mode": mode, "task_score": 1.0 if success else float(info.get("score", 0.0) or 0.0),
              "success": success, "steps": steps, "script_steps": ended,
              "worst_ik": {h.name: {"mm": round(h.worst_mm, 2), "deg": round(h.worst_deg, 2)} for h in (left, right)},
              "start": start, "end": T.report(states()), "trace": trace}
    if record:
        import imageio

        for c, fs in frames.items():
            _write_mp4(fs, out / f"demo_{c}.mp4")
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
    ap.add_argument("--max-steps", type=int, default=1200)
    ap.add_argument("--window", action="store_true")
    ap.add_argument("--no-record", action="store_true")
    ap.add_argument("--mode", default="still")
    ap.add_argument("--trace-every", type=int, default=5)
    ap.add_argument("--cam", default="320x176")
    ap.add_argument("--set", action="append", default=[], help="probe setting, key=value")
    a = ap.parse_args()
    for kv in a.set:
        k, v = kv.split("=")
        P[k] = float(v)
    sys.path.insert(0, str(Path(a.task).resolve().parent))
    run(a.task, a.out, a.max_steps, record=not a.no_record, window=a.window, mode=a.mode, every=a.trace_every,
        cam=tuple(int(v) for v in a.cam.split("x")))
