"""Demo for the nasal-cannula task, run in the yam_arena embodiment.

    python demo.py task.py out_dir [--window] [--max-steps 1800] [--no-record] [--mode full|still|wrap|...]

Every target comes from the layout constants in the task file and the sizes in ``cannkit.py``. The only feedback is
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
MODES = ("full", "still", "wrap", "prongs", "nolift", "hold", "onehand")
P: dict = {}                       # numbers a run can override from the command line (--set name=value)


def frame(approach, closing) -> np.ndarray:
    """Tool rotation whose approach axis (z) and finger-closing axis (x) point along these world directions."""
    z = np.asarray(approach, float) / np.linalg.norm(approach)
    x = np.asarray(closing, float)
    x = x - z * (x @ z)
    x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])


def aimed(pitch: float, yaw: float, sign: float) -> np.ndarray:
    """A hand pointing forward, turned ``yaw`` deg in toward the head and ``pitch`` deg down, fingers one above the other.
    ``sign`` +1 for the left hand."""
    a, b = math.radians(pitch), math.radians(yaw)
    ap = np.array((math.cos(a) * math.cos(b), -sign * math.cos(a) * math.sin(b), -math.sin(a)))
    return frame(ap, (-sign * math.sin(a), 0.0, -sign * math.cos(a)))


def gap(width: float) -> float:
    return min(1.0, max(0.0, width / FULL_OPEN))


class Hand:
    """One arm: smooth moves (IK on the URDF), each starting where the last command left it."""

    def __init__(self, name: str, base_pos):
        from yam_arena import ik
        from yam_arena.constants import READY

        self.name, self.base = name, np.asarray(base_pos, float)
        self.sign = 1.0 if name == "left" else -1.0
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
        from yam_arena import ik

        g0 = self.grip
        n = max(1, round(duration * CONTROL_HZ))
        for k in range(1, n + 1):
            self.grip = g0 + ik.smoothstep(k / n) * (grip - g0)
            self.cmd = np.r_[self.q, self.grip]
            yield

    def move_joints(self, q_goal, duration: float, grip: float | None = None):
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
    from yam_arena import ik

    best = None
    for q6 in (None, -1.0, 1.0, -2.0, 2.0):
        seed = hand.q.copy()
        if q6 is not None:
            seed[5] = q6
        q, pe, re = ik.solve(pos, ik.matrix_to_quat_xyzw(rot), seed, base_pos=hand.base, iters=400)
        room = float(np.minimum(q - ik.LOWER, ik.UPPER - q).min())
        cost = pe + 0.05 * re - 0.001 * min(room, 0.3)
        if best is None or cost < best[1]:
            best = (q, cost)
    return best[0]


GAIN, BIAS_MAX = 0.25, 0.060             # how fast, and how far, a hand corrects for its own sag
TOOL: dict = {}                          # where each hand's tool point actually is (updated every control step)


class Sag:
    """Slowly offsets a hand's command by its measured error, so that its tool point ends up where it is wanted."""

    def __init__(self, hand):
        self.hand, self.bias, self.want = hand, np.zeros(3), None
        self.mask = np.ones(3)               # which directions are corrected (not along a taut tube: that would wind it tight)

    def to(self, pos, rot, correct=True):
        if self.want is not None and correct:
            self.bias = np.clip(self.bias + GAIN * self.mask * (self.want - TOOL[self.hand.name]), -BIAS_MAX, BIAS_MAX)
        self.want = np.asarray(pos, float)
        self.hand._solve(self.want + self.bias, rot)


def glide(sag, target, seconds: float, rot=None, correct=True):
    """Generator: take the hand's tool point in a straight line to ``target`` (and its attitude to ``rot``)."""
    from yam_arena import ik

    start = sag.want if sag.want is not None else sag.hand.pos.copy()
    r0 = sag.hand.rot.copy()
    r1 = r0 if rot is None else rot
    n = max(1, round(seconds * CONTROL_HZ))
    for k in range(1, n + 1):
        s = ik.smoothstep(k / n)
        sag.to(start + s * (np.asarray(target, float) - start), ik.slerp_matrix(r0, r1, s), correct)
        yield


def pull(sag, target, seconds: float, rot=None, limit: float = 0.006, patience: float = 2.0):
    """Generator: like glide without sag correction, but the hand only goes on while it is within ``limit`` of where it
    was sent (its own reading): a taut tube that holds it back makes it wait, and after ``patience`` times the planned
    time it stops where it is."""
    from yam_arena import ik

    start = sag.want if sag.want is not None else sag.hand.pos.copy()
    r0 = sag.hand.rot.copy()
    r1 = r0 if rot is None else rot
    n = max(1, round(seconds * CONTROL_HZ))
    k, spent = 0, 0
    while k < n and spent < patience * n:
        spent += 1
        if float(np.linalg.norm(TOOL[sag.hand.name] - sag.hand.pos)) <= limit:
            k += 1
        s = ik.smoothstep(k / n)
        sag.to(start + s * (np.asarray(target, float) - start), ik.slerp_matrix(r0, r1, s), correct=False)
        yield


def hold(sag, seconds: float):
    for _ in range(max(1, round(seconds * CONTROL_HZ))):
        sag.to(sag.want, sag.hand.rot)
        yield


def script(T, left, right, mode: str, idle_s: float):
    """The whole demo as a generator of control steps."""
    import cannkit as K

    if mode == "still":
        yield from wait(idle_s)
        return
    top = T.TOP
    hx, hy = float(T.HEAD_AT[0]), float(T.HEAD_AT[1])
    hands = (left, right)
    sag = {h.name: Sag(h) for h in hands}
    p = dict(pick_y=0.218, pick_gap=0.030, grip_gap=0.0034, lift=0.090, pitch=20.0, yaw=58.0, slack=-0.001, limit=0.005, limit_down=0.012,
             tip_up=0.007, up_deg=20.0, pre=0.018, belly=0.012,
             w1=(-0.070, 0.205, 0.215), w2=(0.005, 0.150, 0.250), w3=(0.045, 0.085, 0.250), w4=(0.040, 0.083, 0.214),
             t_wrap=2.5, free_gap=0.014, under=0.125, fwd=-0.002, sl=(-0.1365, 0.002, 0.050), sl_pitch=45.0, chin_pitch=20.0, sl_open=0.030, sl_grip=0.0134, chin=(-0.070, 0.0, 0.0), chin_gap=0.026, t_slide=4.0)
    p.update(P)
    if "up_deg" not in P:
        p["up_deg"] = p["pitch"]                                 # the prongs point as far off straight up as the hands point below level

    def both(fn):
        return together(*(fn(h) for h in hands))

    yield from wait(1.5)                                             # let the cannula settle on the board
    # 1. over the tubes just past the board's ends, pointing straight down, fingers either side of the tube
    down = {h.name: frame((0, 0, -1), (-h.sign, 0, 0)) for h in hands}
    pick = {h.name: np.array([T.NOSE_AT[0], h.sign * p["pick_y"], top + T.TUBE_Z]) for h in hands}
    yield from both(lambda h: h.move_joints(best_ik(h, pick[h.name] + [0, 0, 0.08], down[h.name]), 2.5, grip=gap(p["pick_gap"])))
    for h in hands:
        sag[h.name].want = None
    yield from both(lambda h: glide(sag[h.name], pick[h.name] + [0, 0, 0.08], 0.6, down[h.name]))
    yield from both(lambda h: glide(sag[h.name], pick[h.name], 1.5))
    yield from both(lambda h: h.set_grip(gap(p["grip_gap"]), 0.8))
    yield from wait(0.3)
    held = {h.name: abs(float(TOOL[h.name][1])) for h in hands}       # where each hand has the tube (its own reading)
    for h in hands:
        sag[h.name].mask = np.array([1.0, 0.0, 1.0])
        sag[h.name].bias[1] = 0.0
    # 2. lift; turn both hands up to point forward (the prongs turn from lying flat to pointing up); to below the nose
    up = np.array([0.0, 0.0, p["lift"]])
    yield from both(lambda h: glide(sag[h.name], [pick[h.name][0], h.sign * (held[h.name] - p["slack"]), pick[h.name][2] + p["lift"]], 1.5))
    d = np.array([math.sin(math.radians(p["up_deg"])), 0.0, math.cos(math.radians(p["up_deg"]))])     # the way the prongs go in
    tip = np.array([hx + (K.NOSTRIL_X[0] + K.NOSTRIL_X[1]) / 2, hy, top + K.NOSE_Z0 + p["tip_up"]])
    seat = tip - (K.BAR[1] / 2 + K.PRONG_L) * d                      # the nosepiece's middle when the prongs are in
    pre = seat - p["pre"] * d
    fwd = {h.name: aimed(p["pitch"], 0.0, h.sign) for h in hands}
    y_nose = {h.name: held[h.name] - p["slack"] for h in hands}
    belly = np.array([0.0, 0.0, p["belly"]])                           # the tubing hangs this much lower at the nosepiece than at the hands
    yield from both(lambda h: glide(sag[h.name], [pre[0], h.sign * y_nose[h.name], pre[2]] + belly, 3.0, fwd[h.name]))
    yield from both(lambda h: hold(sag[h.name], 0.6))
    yield from both(lambda h: glide(sag[h.name], [seat[0], h.sign * y_nose[h.name], seat[2]] + belly, 1.5))
    yield from both(lambda h: hold(sag[h.name], 0.6))
    if mode == "prongs":
        yield from wait(idle_s)
        return
    # 3. both hands back round the head together, keeping the tubing taut, over the ears and behind them. Each hand
    #    goes on only while its own reading says it is not being held back: the taut tube stops it.
    turned = {h.name: aimed(p["pitch"], p["yaw"], h.sign) for h in hands}
    for key in ("w1", "w2", "w3"):
        w = p[key]
        yield from both(lambda h, w=w: pull(sag[h.name], [hx + w[0], hy + h.sign * w[1], top + w[2]], p["t_wrap"], turned[h.name], p["limit"]))
    w = p["w4"]
    yield from both(lambda h: pull(sag[h.name], [hx + w[0], hy + h.sign * w[1], top + w[2]], 3.0, None, p["limit_down"]))
    yield from wait(0.5)

    def let_go(h):
        """Open a little, then unhook the lower finger from under the tube: straight down behind the ear until the tube
        hangs from the ear by itself, forward under the ear to where it hangs, out to the side, and away."""
        yield from h.set_grip(gap(p["free_gap"]), 0.8)
        yield from wait(0.3)
        at = sag[h.name].want.copy()
        yield from glide(sag[h.name], [at[0], at[1], top + p["under"]], 2.5, correct=False)
        yield from glide(sag[h.name], [hx + p["fwd"], at[1], top + p["under"]], 1.5, correct=False)
        yield from glide(sag[h.name], [hx + p["fwd"], at[1] + h.sign * 0.08, top + p["under"]], 2.0, correct=False)
        yield from glide(sag[h.name], [hx + p["fwd"] - 0.05, at[1] + h.sign * 0.12, top + 0.22], 1.5, correct=False)

    # 4. the left hand lets go (its tube stays over the ear); the right keeps the cannula in place by its tube
    yield from let_go(left)
    if mode == "wrap":
        yield from wait(4.0)
        yield from let_go(right)
        yield from wait(4.0)
        return
    # 5. the left hand takes the slide ring by its ends where it hangs in front of the neck and pushes it up the two
    #    tubes to under the chin, leaving two fingers' slack; the right hand has kept hold of its tube all the while
    sp, cp = math.radians(p["sl_pitch"]), math.radians(p["chin_pitch"])
    ap = np.array([math.cos(sp), 0.0, -math.sin(sp)])
    pinch = frame(ap, (0.0, -1.0, 0.0))
    flat = frame((math.cos(cp), 0.0, -math.sin(cp)), (0.0, -1.0, 0.0))
    from yam_arena.constants import PAD_TIP_PAST_TCP
    ring = np.array([hx + p["sl"][0], hy + p["sl"][1], top + p["sl"][2]])      # where the ring lies on the board after the wrap
    take = ring - (PAD_TIP_PAST_TCP - 0.004) * ap                              # the ends of the pads over the ring's ends
    chin = np.array([hx + p["chin"][0], hy + p["chin"][1], top + K.CHIN_Z - p["chin_gap"]])
    s = sag["left"]
    yield from left.move_joints(best_ik(left, [0.20, 0.20, top + 0.22], pinch), 2.0, grip=gap(p["sl_open"]))
    yield from left.move_joints(best_ik(left, take - 0.05 * ap, pinch), 2.0)
    s.want, s.bias, s.mask = None, np.zeros(3), np.ones(3)
    yield from glide(s, take - 0.05 * ap, 0.8, pinch)
    yield from glide(s, take, 1.5)
    yield from left.set_grip(gap(p["sl_grip"]), 0.8)
    yield from wait(0.3)
    if mode != "nolift":
        yield from glide(s, take + [0.005, 0.0, 0.035], 1.5, flat, correct=False)     # up off the board, the hand flattening out
        yield from glide(s, chin, p["t_slide"], correct=False)                     # and up the tubes to under the chin
        yield from wait(0.5)
    yield from left.set_grip(gap(p["sl_open"]), 0.8)
    yield from glide(s, s.want - 0.07 * left.rot[:, 2], 1.5, correct=False)
    yield from left.move_joints(best_ik(left, [0.20, 0.25, top + 0.22], pinch), 2.0)
    if mode == "hold":
        yield from wait(idle_s)
        return
    # 6. the right hand lets go too
    yield from let_go(right)
    yield from wait(4.0)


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
    emb = yam_arena_embodiment(task=task_path, object_jitter=0, control_hz=CONTROL_HZ, cam_width=cam[0], cam_height=cam[1], headless=not window)
    T = emb.task.module
    obs = emb.reset(Scene(id="cannula-demo", instruction=T.INSTRUCTION))
    left, right = Hand("left", station.BASES["left"]), Hand("right", station.BASES["right"])
    gen = script(T, left, right, mode, idle_s=max_steps / CONTROL_HZ)
    frames: dict[str, list] = {}
    trace = []
    names = list(T.TRACE)
    import cannkit as K

    def snap_frames(o) -> None:
        if record:
            for name, img in o.images.items():
                frames.setdefault(name, []).append(np.asarray(img))

    def states():
        from yam_arena.scene import object_states   # importable only once the simulator has started

        return object_states(emb._env, names)

    HP: dict = {}

    def measure() -> None:
        HP.update(K.hand_points(emb._env))
        for h in ("left", "right"):
            TOOL[h] = np.asarray(HP[h]["tool"], float)

    def hands() -> dict:
        out_ = {}
        for h in (left, right):
            m = HP[h.name]
            out_[h.name] = {"tool_mm": [round(1000 * float(v), 1) for v in m["tool"] - [0.0, 0.0, T.TOP]],
                            "want_mm": [round(1000 * float(v), 1) for v in h.pos - [0.0, 0.0, T.TOP]],
                            "gap_mm": round(1000 * m["gap"], 1),
                            "joint_err_deg": [round(math.degrees(m["q"][i] - float(h.q[i])), 1) for i in range(6)]}
        return out_

    def places(st) -> dict:
        mm = lambda v: [round(1000 * float(x), 1) for x in np.asarray(v, float) - [0.0, 0.0, T.TOP]]   # noqa: E731
        c = st[T.CANNULA]
        out_ = {"nose": mm(c.pos), "wye": mm(c.wye), "L": [mm(c.left[i]) for i in (5, 10, 13, 20)], "R": [mm(c.right[i]) for i in (5, 10, 13, 20)]}
        if T.SLIDER in st:
            out_["slider"] = mm(st[T.SLIDER].pos) + [round(float(v), 2) for v in K.rotation(st[T.SLIDER].quat_xyzw)[:, 2]]
        out_["Lend"], out_["Rend"] = mm(c.left[-1]), mm(c.right[-1])
        out_["S"] = [mm(c.supply[k]) for k in (0, 1, 2, 4, 6)]
        return out_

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
            trace.append({"step": steps, "score": info.get("score"), "task": T.report(st), "hands": hands(), "places": places(st)})
        if steps % 40 == 0 and trace:
            t = trace[-1]
            print(f"step {steps} score {t['score']} {t['task']} {t['hands']} {t['places']}", flush=True)
        if res.terminated:
            success = res.termination_reason == "success"
            break
        if ended is not None and steps - ended >= hold_s * CONTROL_HZ:
            break
    result = {"mode": mode, "task_score": 1.0 if success else float(info.get("score", 0.0) or 0.0), "success": success, "steps": steps,
              "script_steps": ended, "set": {k: v for k, v in P.items()},
              "worst_ik": {h.name: {"mm": round(h.worst_mm, 2), "deg": round(h.worst_deg, 2)} for h in (left, right)},
              "start": start, "end": {"task": T.report(states()), "places": places(states())}, "trace": trace}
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


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("task")
    ap.add_argument("out")
    ap.add_argument("--max-steps", type=int, default=1800)
    ap.add_argument("--window", action="store_true")
    ap.add_argument("--no-record", action="store_true")
    ap.add_argument("--mode", default="full", choices=MODES)
    ap.add_argument("--trace-every", type=int, default=5)
    ap.add_argument("--cam", default="320x176")
    ap.add_argument("--set", action="append", default=[], help="name=value overrides for the script's numbers (tuples as a,b,c)")
    a = ap.parse_args()
    for kv in a.set:
        k, v = kv.split("=", 1)
        P[k] = tuple(float(x) for x in v.split(",")) if "," in v else float(v)
    sys.path.insert(0, str(Path(a.task).resolve().parent))
    run(a.task, a.out, a.max_steps, record=not a.no_record, window=a.window, mode=a.mode, every=a.trace_every,
        cam=tuple(int(v) for v in a.cam.split("x")))
