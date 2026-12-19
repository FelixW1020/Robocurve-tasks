"""Demo for the glucose-meter control check, run in the yam_arena embodiment.

    python demo.py task.py out_dir [--window] [--max-steps 1800] [--no-record] [--mode full|onehand|still]

1. The left hand, pointing straight down, takes hold of the meter across its width at the end away from the strip
   port. Meanwhile the right hand, leaning 25 degrees back toward the arms, takes the test strip out of the foam block
   by its two edges near its tip, and brings it level to just in front of the port.
2. The right hand starts the strip into the port, lets go, closes its fingers and pushes the strip's end home with its
   fingertips (the meter comes on); then it moves away.
3. The left hand lifts the meter, carries it across to the cap, brings the strip's tip over the middle of the drop and
   lowers it into the drop. It holds there until the strip has filled (the meter beeps and starts counting).
4. It lifts clear, lays the meter flat on the table and lets go while the countdown runs out to the result.

Controls: ``--mode onehand`` does steps 1 and 2 with the right hand only, nothing holding the meter; ``--mode still``
keeps both arms still.

Every target comes from the layout constants in the task file and the sizes in ``meterkit.py``. The only feedback is
each hand's own measured position (the robot's proprioception): to correct an arm's sag before a placement, and to
line the strip up with the meter where the other hand is actually holding it. The demo never reads the meter's, the
strip's or the cap's state.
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
    for q6 in (None, -1.57, -0.8, 0.8, 1.57):
        seed = hand.q.copy()
        if q6 is not None:
            seed[5] = q6
        q, pe, re = ik.solve(pos, ik.matrix_to_quat_xyzw(rot), seed, base_pos=hand.base, iters=400)
        cost = pe + 0.05 * re
        if best is None or cost < best[1]:
            best = (q, cost)
    return best[0]


TOOL: dict = {}                          # where each hand's tool point actually is (updated every control step)
AIM_MAX = 0.015                          # the most a placement is aimed off to make up for an arm's sag

# Both hands close their fingers across the table (along y): the left on the meter's two long sides, the right on the
# strip's two edges. The left points straight down. The right leans 35 degrees back toward the arms: two hands pointing
# straight down 9 cm apart, as the strip and the meter need them, collide at the wrist.
DOWN = frame((0.0, 0.0, -1.0), (0.0, -1.0, 0.0))
LEAN = math.radians(25.0)
STRIP_AP = np.array([math.sin(LEAN), 0.0, -math.cos(LEAN)])     # the right hand's approach: down and away from the arms
LEANED = frame(STRIP_AP, (0.0, -1.0, 0.0))

# -- the left hand: the meter -------------------------------------------------------------------------------------------
HOLD_IN = 0.075                          # it holds the meter this far in from the port's mouth (near the far end)
HOLD_Z = 0.014                           # tool height: the pads' tips just off the table, the pads on the 21 mm sides
METER_OPEN, METER_SHUT = 0.072, 0.0535   # finger gap round the 56 mm meter / commanded on it
DROP_OVER, DROP_ON = 0.005, 0.0006       # the strip's tip is brought over the middle of the drop this far above the cap's
                                         # top, then lowered to this far above it (the drop is 2.5 mm tall)
FILL_HOLD = 1.2                          # s it stays there (the strip fills in 0.5 s)
BACK = 0.030                             # then the meter is drawn back this far before it is laid down

# -- the right hand: the strip ------------------------------------------------------------------------------------------
TIP_GRIP = 0.0080                        # the strip is held 2.5 mm short of the pads' tips: the tool point this far back
                                         # from it along the hand's approach
PINCH_FROM_TIP = 0.0060                  # the pads' middle line crosses the strip this far from its tip (they are 15 mm
                                         # wide there, and their front corner then stays 4 mm short of the meter's end)
STRIP_OPEN, STRIP_SHUT = 0.020, 0.0044   # finger gap round the 6 mm strip / commanded on it
DRAW = 0.014                             # the strip is drawn this far out of the slit before it is lifted
ABOVE_PORT = 0.015                       # it comes to the port this far above it (higher, the two wrists come close)
END_HIGH = 0.001                         # the strip is carried this much high: its far end droops about a millimetre
SHY = 0.006                              # its contact end waits this far in front of the port's mouth
# The strip slips a few millimetres in the fingers against the port's sprung contact, so the pinch only starts it; the
# closed fingertips then push its end the rest of the way, as a thumb would.
PAD_HALF = 0.0077                        # half the width of a fingertip
PAD_FRONT = (TIP_GRIP + PAD_HALF * math.tan(LEAN)) * math.sin(LEAN) + PAD_HALF * math.cos(LEAN)   # the leaning fingers'
                                         # front edge at the strip's height, this far ahead of the tool point
POKE_FROM, POKE_TO = 0.025, 0.0165       # that edge starts this far in front of the port's mouth and ends this far (a
                                         # seated strip's tip is 19 mm out)
OVER = 0.0010                            # and is pushed this far past home, against the port's end wall


def aim(hand, target):
    """Correct ``target`` once for the hand's measured sag, by at most AIM_MAX."""
    target = np.asarray(target, float)
    off = target - TOOL[hand.name]
    n = float(np.linalg.norm(off))
    if n > AIM_MAX:
        off = off * AIM_MAX / n
    return target + off


def settle(hand, target, rounds: int = 2):
    for _ in range(rounds):
        yield from chain(hand.move(aim(hand, target), 0.5), wait(0.3))


def hold_point(T) -> np.ndarray:
    """The left tool point on the meter as it lies at the start."""
    return np.array([T.MOUTH_X + HOLD_IN, T.METER_XY[1], T.TOP + HOLD_Z])


def strip_grip(T, strip_mid) -> np.ndarray:
    """The right tool point for a level strip whose middle is at ``strip_mid`` (tip toward -x)."""
    import meterkit as K

    return np.asarray(strip_mid, float) + [-K.STRIP_L / 2 + PINCH_FROM_TIP, 0.0, 0.0] - TIP_GRIP * STRIP_AP


def strip_mid_for_end(T, end_x: float, y: float, z: float) -> np.ndarray:
    """The middle of a level strip whose contact end is at ``end_x``."""
    import meterkit as K

    return np.array([end_x - K.STRIP_L / 2, y, z])


def take_meter(T, left):
    """Take hold of the meter near its far end and keep it down."""
    at = hold_point(T)
    yield from left.move_joints(best_ik(left, at + [0.0, 0.0, 0.07], DOWN), 2.5, grip=gap(METER_OPEN))
    yield from chain(left.move(at, 1.5), wait(0.2))
    yield from settle(left, at, 1)
    yield from chain(left.set_grip(gap(METER_SHUT), 0.6), wait(0.3))


def take_strip(T, right):
    """Take the strip out of the foam block by its edges, near its tip, and lift it clear."""
    at = strip_grip(T, T.strip_start())
    yield from right.move_joints(best_ik(right, at + [0.0, 0.0, 0.06], LEANED), 2.5, grip=gap(STRIP_OPEN))
    yield from chain(right.move(at, 1.5), wait(0.2))
    yield from settle(right, at, 1)
    yield from chain(right.set_grip(gap(STRIP_SHUT), 0.5), wait(0.3))
    yield from right.move(right.pos + [-DRAW, 0.0, 0.0], 1.0)             # straight out of the slit
    yield from right.move(right.pos + [0.0, 0.0, 0.035], 1.0)


def insert(T, right, meter_y: float, mouth):
    """Bring the strip level to the port (``mouth()`` gives its mouth's place along the table now, ``meter_y`` across
    it) and start it in; let go, and push its end home with the closed fingertips; then move away."""
    import meterkit as K

    z = T.TOP + K.PORT_Z + END_HIGH
    mouth_x = mouth()
    shy = strip_grip(T, strip_mid_for_end(T, mouth_x - SHY, meter_y, z))
    home = strip_grip(T, strip_mid_for_end(T, mouth_x + K.PORT_DEPTH + OVER, meter_y, z))
    yield from right.move(shy + [0.0, 0.0, ABOVE_PORT], 2.0)
    yield from right.move(shy, 1.0)
    yield from settle(right, shy)
    off = right.pos - shy                                                   # the sag correction, kept from here on
    yield from chain(right.move(home + off, 2.5), wait(0.3))
    yield from chain(right.set_grip(gap(STRIP_OPEN), 0.5), wait(0.2))
    behind = np.array([mouth() - POKE_FROM - PAD_FRONT, home[1], home[2]]) + off     # the meter creeps as the strip goes in
    yield from right.move(behind, 1.0)
    yield from chain(right.set_grip(0.0, 0.5), wait(0.2))
    yield from chain(right.move(behind + [POKE_FROM - POKE_TO, 0.0, 0.0], 1.2), wait(0.4))
    yield from right.move(right.pos + [-0.010, 0.0, 0.0], 0.5)
    yield from right.move(right.pos + [0.0, 0.0, 0.05], 1.0, grip=gap(STRIP_OPEN))
    yield from right.move(right.pos + [-0.05, -0.12, 0.02], 2.0)


def sample(T, left):
    """Lift the meter, bring the strip's tip over the middle of the drop and lower it into the drop; hold while the
    strip fills; then lay the meter down and let go."""
    import meterkit as K

    tip_to_tool = HOLD_IN + (K.STRIP_L - K.PORT_DEPTH)                    # from the seated strip's tip to the tool point
    y = T.CAP_XY[1]

    def tool_z(above_cap: float) -> float:                                # tool height for the tip this far above the cap
        return T.TOP + HOLD_Z + (K.CAP_H + above_cap - K.PORT_Z)

    start = left.pos.copy()
    yield from left.move([start[0], start[1], tool_z(DROP_OVER)], 0.8)
    yield from left.move([start[0], y, tool_z(DROP_OVER)], 2.0)
    over = np.array([T.CAP_XY[0] + tip_to_tool, y, tool_z(DROP_OVER)])
    yield from left.move(over, 1.5)
    yield from settle(left, over)
    off = left.pos - over
    yield from left.move(np.array([over[0], y, tool_z(DROP_ON)]) + off, 2.0)
    yield from wait(FILL_HOLD)
    yield from left.move(left.pos + [0.0, 0.0, DROP_OVER], 0.6)
    back = left.pos + [BACK, 0.0, 0.0]
    yield from left.move(back, 1.2)
    yield from left.move([back[0], back[1], T.TOP + HOLD_Z + 0.001], 1.0)   # down onto the table
    yield from chain(left.set_grip(gap(METER_OPEN), 0.6), wait(0.2))
    yield from left.move(left.pos + [0.0, 0.0, 0.07], 1.2)
    yield from left.move(left.pos + [0.03, 0.10, 0.0], 1.5)


def script(T, left, right, mode: str = "full", idle_s: float = 60.0):
    yield from wait(0.3)
    if mode == "still":
        yield from wait(idle_s)
        return
    if mode == "onehand":
        yield from take_strip(T, right)
        yield from insert(T, right, float(T.METER_XY[1]), lambda: float(T.MOUTH_X))
        yield from wait(2.0)
        return
    yield from together(take_meter(T, left), take_strip(T, right))
    # the meter is where the left hand has it, across the table and along it
    yield from insert(T, right, float(TOOL["left"][1]), lambda: float(TOOL["left"][0]) - HOLD_IN)
    yield from sample(T, left)
    yield from wait(3.5)                                                   # the rest of the 5 s countdown


def _write_mp4(frames, path: Path) -> None:
    import imageio

    with imageio.get_writer(path, fps=CONTROL_HZ, codec="libx264", quality=8, macro_block_size=None,
                            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"]) as w:
        for f in frames:
            w.append_data(f)


def run(task_path: str, out_dir: str, max_steps: int = 1800, record: bool = True, window: bool = False,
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
    obs = emb.reset(Scene(id="glucose-demo", instruction=T.INSTRUCTION))
    left, right = Hand("left", station.BASES["left"]), Hand("right", station.BASES["right"])
    gen = script(T, left, right, mode, idle_s=max_steps / CONTROL_HZ)
    frames: dict[str, list] = {}
    trace = []

    def snap(o) -> None:
        if record:
            for name, img in o.images.items():
                frames.setdefault(name, []).append(np.asarray(img))

    def states():
        from yam_arena.scene import object_states   # importable only once the simulator has started

        return object_states(emb._env, [T.METER, T.STRIP, T.CAP])

    def measure() -> None:
        from meterkit import finger_points

        TOOL["left"], TOOL["right"] = (np.asarray(p, float) for p in finger_points(emb._env))

    def hands() -> dict:
        from meterkit import _np

        out_ = {}
        for h in (left, right):
            robot = emb._env.unwrapped.scene[f"{h.name}_robot"]
            q, names = _np(robot.data.joint_pos)[0], list(robot.joint_names)
            out_[h.name] = {"tool_mm": [round(1000 * float(v), 1) for v in TOOL[h.name] - [0.0, 0.0, T.TOP]],
                            "want_mm": [round(1000 * float(v), 1) for v in h.pos - [0.0, 0.0, T.TOP]],
                            "gap_mm": round(1000 * sum(abs(float(q[names.index(j)])) for j in ("joint7", "joint8")), 1)}
        return out_

    def places(st) -> dict:
        mm = lambda v: [round(1000 * float(x), 1) for x in np.asarray(v, float) - [0.0, 0.0, T.TOP]]   # noqa: E731
        return {"meter": mm(st[T.METER].pos), "strip": mm(st[T.STRIP].pos), "cap": mm(st[T.CAP].pos),
                "contact_mm": {k: round(1000 * v, 2) for k, v in st[T.METER].joints.items()}}

    snap(obs)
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
        snap(res.observation)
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
    ap.add_argument("--max-steps", type=int, default=1800)
    ap.add_argument("--window", action="store_true", help="show the Isaac Sim window on the instance's desktop")
    ap.add_argument("--no-record", action="store_true")
    ap.add_argument("--mode", default="full", choices=("full", "onehand", "still"))
    ap.add_argument("--trace-every", type=int, default=5, help="steps between entries of the trace in result.json")
    ap.add_argument("--cam", default="320x176", help="recorded frame size, e.g. 640x352")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.task).resolve().parent))
    run(a.task, a.out, a.max_steps, record=not a.no_record, window=a.window, mode=a.mode, every=a.trace_every,
        cam=tuple(int(v) for v in a.cam.split("x")))
