"""Demo for the thermometer-calibration task, run in the yam_arena embodiment.

    python demo.py task.py out_dir [--window] [--max-steps 1200] [--no-record] [--mode full|nohold|blind|still]

1. The left hand comes in level from the left and pinches the red sheath handle near its end: the hex nut under the
   head is now held still.
2. The right hand comes straight down on the dial's head and takes it by its rim with its fingertips, so its wrist
   camera looks down on the dial face.
3. It reads the dial in that camera's picture (where the pointer stands against the scale's marks) and turns the head
   by the amount that takes the error out; it looks again and corrects once or twice more.
4. Both hands let go and draw back.

Controls: ``--mode nohold`` does the same with the left hand kept away (the whole thermometer turns in the ice and
the reading does not change); ``--mode blind`` holds the handle and turns the head a fixed amount without looking;
``--mode still`` keeps both arms still.

Every target comes from the layout constants in the task file and the sizes in ``thermokit.py``. The feedback used is
what the robot has: each hand's own measured position (to correct an arm's sag) and the right wrist camera's picture.
The demo never reads the thermometer's state.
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


def turn_z(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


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


TOOL: dict = {}                          # where each hand's tool point actually is (updated every control step)
SEEN: dict = {}                          # the latest camera pictures (updated every control step)
NOTES: dict = {"looks": []}              # what the demo read and did, for result.json
AIM_MAX = 0.015                          # the most a placement is aimed off to make up for an arm's sag

# -- the left hand: the handle ----------------------------------------------------------------------------------------
TILT = math.radians(15.0)                # it comes in from the left, 15 degrees below level
AP = np.array([0.0, -math.cos(TILT), -math.sin(TILT)])
CAGE = frame(AP, (-1.0, 0.0, 0.0))       # fingers closing along x, across the handle; the wrist camera uppermost
BACK = 0.10                              # it starts and ends this far back along its approach
HOLD = 0.115                             # it takes the handle this far out from the stem
HANDLE_OPEN, HANDLE_SHUT = 0.030, 0.0060  # finger gap round the 8 mm handle / commanded on it

# -- the right hand: the head -----------------------------------------------------------------------------------------
RIGHT_DOWN = frame((0.0, 0.0, -1.0), (1.0, 0.0, 0.0))   # straight down, fingers closing along x; its wrist camera is
                                                        # then on the handle's side, where the pointer points
ABOVE = 0.024                            # it comes down onto the head from this far above
HEAD_OPEN, HEAD_SHUT = 0.062, 0.0405     # finger gap round the 44 mm head / commanded on it
TURN_MAX = 25.0                          # degrees: the most one correction turns the head
GOOD_ENOUGH = 0.5                        # F: stop correcting when the reading is this close to 32
LOOKS = 3                                # at most this many readings

# -- reading the dial in the wrist camera's picture ---------------------------------------------------------------------
# Angles are in the tool's own frame, on the dial face (the plane of the tool point): theta is measured clockwise
# (seen from the camera) from the direction of the camera, so the pointer stands near theta 0.
SCAN = np.arange(-86.0, 60.01, 0.25)     # degrees: the part of the dial the camera sees
TICK_BAND = np.linspace(0.0170, 0.0182, 4)        # radii crossed by the 10 F marks only
HAND_BAND = np.linspace(0.0166, 0.0188, 6)        # the pointer is found at the same radii, so that a head held a
                                                  # little off centre shifts it and the marks beside it alike
CLEAR_OF_HAND = 4.0                      # degrees: marks nearer the pointer than this are partly hidden by it
TICK_DARK = 0.22                         # a mark: the red channel this fraction darker than the bare face
RED_MIN = 40.0                           # the pointer: red exceeding green and blue by this much (0..255)
CENTRES = [(dx, dy) for dx in (-0.001, -0.0005, 0.0, 0.0005, 0.001)      # where the dial's centre may be, from the
           for dy in (-0.002, -0.0015, -0.001, -0.0005, 0.0, 0.0005, 0.001, 0.0015, 0.002)]   # tool point (m)


def wrist_camera(side: str, width: int, height: int):
    """The wrist camera in the tool's frame: its position, its right, up and forward axes, and its lens at this
    picture size (the rig's calibration, as shipped with the embodiment)."""
    from yam_arena import station
    from yam_arena.constants import TCP_OFFSET
    from yam_arena.urdf import quat_xyzw_to_matrix

    cam = station.wrist_camera(side)
    rot = quat_xyzw_to_matrix(np.array(cam.rot_xyzw))                # opengl: looks along -z, +y up, +x right
    return np.array(cam.pos) - np.array(TCP_OFFSET), rot[:, 0], rot[:, 1], -rot[:, 2], cam.lens.resized(width, height)


def dial_pixels(cam, radius, theta_deg, centre=(0.0, 0.0)):
    """Picture coordinates (u, v) of points on the dial face at ``radius`` and ``theta_deg`` (arrays broadcast) from
    the dial's ``centre`` (its place in the tool's frame; the tool point if the head is held dead centre)."""
    pos, right, up, fwd, lens = cam
    t = np.radians(np.asarray(theta_deg, float))
    r = np.asarray(radius, float)
    p = np.stack(np.broadcast_arrays(centre[0] + r * np.sin(t), centre[1] - r * np.cos(t), np.zeros_like(r * t)), axis=-1)
    d = p - pos
    depth = d @ fwd
    return lens.cx + lens.fx * (d @ right) / depth, lens.cy - lens.fy * (d @ up) / depth


def sample(channel, u, v):
    """Bilinear samples of a 2-D array at picture coordinates; NaN outside the picture."""
    h, w = channel.shape
    u, v = np.asarray(u, float), np.asarray(v, float)
    ok = (u >= 0) & (u <= w - 1) & (v >= 0) & (v <= h - 1)
    u0 = np.clip(np.floor(u), 0, w - 2).astype(int)
    v0 = np.clip(np.floor(v), 0, h - 2).astype(int)
    fu, fv = np.clip(u - u0, 0, 1), np.clip(v - v0, 0, 1)
    out = (channel[v0, u0] * (1 - fu) * (1 - fv) + channel[v0, u0 + 1] * fu * (1 - fv)
           + channel[v0 + 1, u0] * (1 - fu) * fv + channel[v0 + 1, u0 + 1] * fu * fv)
    return np.where(ok, out, np.nan)


def scale_marks(red, cam, centre) -> dict:
    """The scale's 10 F marks as seen round a supposed dial ``centre``: their angles, which mark each is (0 for
    0 F, 1 for 10 F, ...) and how unevenly they are spaced (degrees rms; a wrong centre spreads them unevenly)."""
    import thermokit as K

    u, v = dial_pixels(cam, TICK_BAND[:, None], SCAN[None, :], centre)
    band = np.nanmean(sample(red, u, v), axis=0)                             # dark in the red channel: ink, not pointer
    seen = np.isfinite(band)
    if seen.sum() < 0.5 * len(SCAN):
        return {"marks": [], "index": [], "uneven": 99.0}
    face = float(np.nanpercentile(band, 80))
    dark = np.where(seen, (face - band) / max(face, 1.0), 0.0)
    found, k = [], 0                                                         # (angle, how dark) of every dark run
    while k < len(SCAN):
        if dark[k] >= TICK_DARK:
            j = k
            while j + 1 < len(SCAN) and dark[j + 1] >= TICK_DARK:
                j += 1
            w = dark[k:j + 1]
            found.append((float((SCAN[k:j + 1] * w).sum() / w.sum()), float(w.sum())))
            k = j + 1
        else:
            k += 1
    # the 10 F marks are the bold ones, one step apart, starting with the scale's first mark (0 F); a 2 F mark that
    # strayed into the band is fainter, and a mark under the pointer may be missing
    step = 10.0 * K.DEG_PER_F
    bold = [f for f in found if f[1] >= 0.45 * max(g[1] for g in found)] if found else []
    marks, index = ([bold[0][0]], [0]) if bold else ([], [])
    for angle, _ in bold[1:]:
        n = round((angle - marks[-1]) / step)
        if n >= 1 and abs(angle - marks[-1] - n * step) <= 2.5:
            marks.append(angle)
            index.append(index[-1] + n)
    if len(marks) < 3:
        return {"marks": marks, "index": index, "uneven": 99.0}
    zero = float(np.mean([m - i * step for m, i in zip(marks, index)]))
    uneven = float(np.sqrt(np.mean([(m - zero - i * step) ** 2 for m, i in zip(marks, index)])))
    return {"marks": marks, "index": index, "zero": zero, "uneven": uneven}


def read_dial(image, side: str = "right") -> dict:
    """Read the thermometer from the wrist camera's picture, the head held in the fingertips: where the pointer
    stands (degrees F) between the scale's own 10 F marks, counted from the scale's first mark (0 F). The head may
    sit a millimetre or so off the tool point: the dial's centre is taken where the marks come out evenly spaced."""
    import thermokit as K

    img = np.asarray(image).astype(float)
    cam = wrist_camera(side, img.shape[1], img.shape[0])
    red, green, blue = img[..., 0], img[..., 1], img[..., 2]
    tries = [(centre, scale_marks(red, cam, centre)) for centre in CENTRES]
    most = max(len(t[1]["marks"]) for t in tries)
    if most < 3:
        return {"ok": False, "why": "fewer than three marks found", "marks": most}
    centre, got = min((t for t in tries if len(t[1]["marks"]) >= max(3, most - 1)), key=lambda t: t[1]["uneven"])
    marks, index = got["marks"], got["index"]
    out = {"ok": False, "centre_mm": [round(1000 * c, 2) for c in centre], "marks": [round(m, 2) for m in marks],
           "uneven_deg": round(got["uneven"], 2)}

    # the pointer: red
    u, v = dial_pixels(cam, HAND_BAND[:, None], SCAN[None, :], centre)
    redness = np.nan_to_num(sample(red - np.maximum(green, blue), u, v), nan=0.0)
    weight = np.clip(redness - RED_MIN, 0.0, None).sum(axis=0)
    if weight.sum() <= 0:
        return {**out, "why": "pointer not found"}
    peak = int(np.argmax(weight))
    near = np.abs(SCAN - SCAN[peak]) <= 8.0                                    # one pointer, not stray red elsewhere
    hand = float((SCAN[near] * weight[near]).sum() / weight[near].sum())
    # read it between the nearest clear marks either side of it; failing that, from the whole row of marks
    below = [(m, i) for m, i in zip(marks, index) if m <= hand - CLEAR_OF_HAND]
    above = [(m, i) for m, i in zip(marks, index) if m >= hand + CLEAR_OF_HAND]
    if below and above:
        (m0, i0), (m1, i1) = below[-1], above[0]
        reads = 10.0 * (i0 + (i1 - i0) * (hand - m0) / (m1 - m0))
    else:
        reads = (hand - got["zero"]) / K.DEG_PER_F
    out.update(ok=True, pointer_at=round(hand, 2), reads_f=round(float(reads), 2))
    return out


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


def hold_handle(T, left):
    """Take the sheath handle near its end, from the left."""
    import thermokit as K

    at = T.tip_start() + [0.0, 0.0, K.NUT_Z + K.NUT_H / 2] + HOLD * T.HANDLE_DIR
    back = at - AP * BACK
    yield from left.move_joints(best_ik(left, back, CAGE), 2.5, grip=gap(HANDLE_OPEN))
    yield from settle(left, back, 1)
    yield from left.move(at, 2.0)
    yield from settle(left, at)
    yield from chain(left.set_grip(gap(HANDLE_SHUT), 0.6), wait(0.3))


def take_head(T, right):
    """Come down on the dial's head and take its rim in the fingertips: the tool point on the dial face."""
    import thermokit as K

    at = T.tip_start() + [0.0, 0.0, K.HEAD_Z + K.HEAD_H]
    yield from right.move_joints(best_ik(right, at + [0.0, 0.0, ABOVE], RIGHT_DOWN), 2.5, grip=gap(HEAD_OPEN))
    yield from settle(right, at + [0.0, 0.0, ABOVE], 1)
    yield from right.move(at, 1.2)
    yield from settle(right, at)
    yield from chain(right.set_grip(gap(HEAD_SHUT), 0.6), wait(0.4))


def turn_head(right, deg: float, state: dict):
    """Turn the hand (and the head in it) ``deg`` counter-clockwise from above, about the tool point."""
    state["turned"] += deg
    yield from right.move(right.pos, max(0.8, abs(deg) / 12.0), rot=turn_z(state["turned"]) @ RIGHT_DOWN)
    yield from wait(0.6)


def calibrate(T, right, blind: bool):
    """Read the dial and turn the head until it reads 32 F."""
    import thermokit as K

    state = {"turned": 0.0}
    if blind:
        yield from turn_head(right, math.degrees(T.needed_turn(6.0)), state)
        NOTES["turned_deg"] = round(state["turned"], 2)
        return
    for look in range(LOOKS):
        yield from wait(0.3)
        got = read_dial(SEEN["right_cam"])
        NOTES["looks"].append(got)
        NOTES.setdefault("pictures", []).append(np.array(SEEN["right_cam"]))
        if not got["ok"]:
            break
        error = got["reads_f"] - 32.0
        if abs(error) <= GOOD_ENOUGH:
            break
        deg = float(np.clip(math.degrees(T.needed_turn(error)), -TURN_MAX, TURN_MAX))
        yield from turn_head(right, deg, state)
    NOTES["turned_deg"] = round(state["turned"], 2)


def let_go(right, left, held: bool):
    def right_away():
        yield from chain(right.set_grip(gap(HEAD_OPEN), 0.6), wait(0.2))
        yield from right.move(right.pos + [0.0, 0.0, ABOVE], 1.0)
        yield from right.move(right.pos + [-0.06, -0.08, 0.0], 1.5)

    def left_away():
        yield from chain(left.set_grip(gap(HANDLE_OPEN), 0.6), wait(0.2))
        yield from left.move(left.pos - AP * BACK, 2.0)

    yield from together(right_away(), left_away() if held else wait(0.1))


def script(T, left, right, mode: str = "full", idle_s: float = 60.0):
    yield from wait(0.3)
    if mode == "still":
        yield from wait(idle_s)
        return
    held = mode != "nohold"
    if held:
        yield from together(hold_handle(T, left), take_head(T, right))
    else:
        yield from take_head(T, right)
    yield from calibrate(T, right, blind=(mode == "blind"))
    yield from let_go(right, left, held)
    yield from wait(2.0)


def _write_mp4(frames, path: Path) -> None:
    import imageio

    with imageio.get_writer(path, fps=CONTROL_HZ, codec="libx264", quality=8, macro_block_size=None,
                            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"]) as w:
        for f in frames:
            w.append_data(f)


def run(task_path: str, out_dir: str, max_steps: int = 1200, record: bool = True, window: bool = False,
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
    obs = emb.reset(Scene(id="thermometer-demo", instruction=T.INSTRUCTION))
    left, right = Hand("left", station.BASES["left"]), Hand("right", station.BASES["right"])
    gen = script(T, left, right, mode, idle_s=max_steps / CONTROL_HZ)
    frames: dict[str, list] = {}
    trace = []

    def snap(o) -> None:
        for name, img in o.images.items():
            SEEN[name] = np.asarray(img)
            if record:
                frames.setdefault(name, []).append(np.asarray(img))

    def states():
        from yam_arena.scene import object_states   # importable only once the simulator has started

        return object_states(emb._env, [T.THERMO])

    def measure() -> None:
        from thermokit import finger_points

        TOOL["left"], TOOL["right"] = (np.asarray(p, float) for p in finger_points(emb._env))

    def hands() -> dict:
        from thermokit import _np

        out_ = {}
        for h in (left, right):
            robot = emb._env.unwrapped.scene[f"{h.name}_robot"]
            q, names = _np(robot.data.joint_pos)[0], list(robot.joint_names)
            out_[h.name] = {"tool_mm": [round(1000 * float(v), 1) for v in TOOL[h.name] - [0.0, 0.0, T.TOP]],
                            "want_mm": [round(1000 * float(v), 1) for v in h.pos - [0.0, 0.0, T.TOP]],
                            "gap_mm": round(1000 * sum(abs(float(q[names.index(j)])) for j in ("joint7", "joint8")), 1)}
        return out_

    snap(obs)
    measure()
    start = T.report(states())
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
            trace.append({"step": steps, "score": info.get("score"), "task": T.report(states()), "hands": hands()})
        if steps % 40 == 0 and trace:
            t = trace[-1]
            print(f"step {steps} score {t['score']} {t['task']} {t['hands']}", flush=True)
        if res.terminated:
            success = res.termination_reason == "success"
            break
        if ended is not None and steps - ended >= hold_s * CONTROL_HZ:
            break
    pictures = NOTES.pop("pictures", [])
    result = {"lot": T.LOT, "mode": mode, "task_score": 1.0 if success else float(info.get("score", 0.0) or 0.0),
              "success": success, "steps": steps, "script_steps": ended, "read": dict(NOTES),
              "worst_ik": {h.name: {"mm": round(h.worst_mm, 2), "deg": round(h.worst_deg, 2)} for h in (left, right)},
              "start": start, "end": T.report(states()), "trace": trace}
    import imageio

    for k, picture in enumerate(pictures):
        imageio.imwrite(out / f"look_{k}.png", picture)
    if record:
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
    ap.add_argument("--max-steps", type=int, default=1200)
    ap.add_argument("--window", action="store_true", help="show the Isaac Sim window on the instance's desktop")
    ap.add_argument("--no-record", action="store_true")
    ap.add_argument("--mode", default="full", choices=("full", "nohold", "blind", "still"))
    ap.add_argument("--trace-every", type=int, default=5, help="steps between entries of the trace in result.json")
    ap.add_argument("--cam", default="320x176", help="recorded frame size, e.g. 640x352")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.task).resolve().parent))
    run(a.task, a.out, a.max_steps, record=not a.no_record, window=a.window, mode=a.mode, every=a.trace_every,
        cam=tuple(int(v) for v in a.cam.split("x")))
