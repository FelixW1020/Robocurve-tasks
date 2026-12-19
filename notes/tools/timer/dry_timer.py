"""Dry run of the timer demo on the Mac: the whole plan with ideal tracking, IK errors, joint steps, the two arms'
closest approach (real collision meshes), the table, and how far the plan turns the timer."""
import math, os, sys
import numpy as np
TASK = "/Users/felixwang1020/wt-timer/tasks/set-a-wind-up-kitchen-timer"
sys.path.insert(0, TASK)
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
from yam_arena import station, task_file, ik


def main(lot, mode, geo=True):
    os.environ["TIMER_LOT"] = lot
    T = task_file.load(TASK + "/task.py").module
    import importlib, demo as D
    importlib.reload(D)
    if geo:
        import armgeo as G
    left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    steps, worst = 0, {"left": 0.0, "right": 0.0}
    prev = {"left": left.q.copy(), "right": right.q.copy()}
    lo = {h: np.full(6, 9.0) for h in prev}; hi = {h: np.full(6, -9.0) for h in prev}
    near, low, where = 9.0, 9.0, None
    for _ in D.script(T, left, right, mode, idle_s=5.0):
        steps += 1
        for h in (left, right):
            D.TOOL[h.name] = h.pos.copy()                # ideal tracking
            worst[h.name] = max(worst[h.name], float(np.abs(h.q - prev[h.name]).max()))
            prev[h.name] = h.q.copy()
            lo[h.name], hi[h.name] = np.minimum(lo[h.name], h.q), np.maximum(hi[h.name], h.q)
        if geo and steps % 4 == 0:
            pl = G.arm_points("left", left.q, left.grip); pr = G.arm_points("right", right.q, right.grip)
            d = G.closest(pl, pr)
            if d[0] < near:
                near, where = d[0], (steps, d[1], d[2])
            low = min(low, min(float(v[:, 2].min()) for v in list(pl.values()) + list(pr.values())) - T.TOP)
    print(f"lot {lot} {mode}: {steps} steps ({steps/20:.1f} s)")
    for h in (left, right):
        print(f"  {h.name}: worst IK {h.worst_mm:.2f} mm {h.worst_deg:.2f} deg, biggest joint step {math.degrees(worst[h.name]):.1f} deg; "
              f"joint ranges {np.degrees(lo[h.name]).round(0)} .. {np.degrees(hi[h.name]).round(0)}")
    print(f"  limits {np.degrees(ik.LOWER).round(0)} .. {np.degrees(ik.UPPER).round(0)}")
    if geo:
        print(f"  arms closest {1000*near:.0f} mm at {where}; lowest arm point {1000*low:.0f} mm above the table")


if __name__ == "__main__":
    for lot in ("A", "B"):
        for mode in (sys.argv[1:] or ["full", "direct", "onehand"]):
            main(lot, mode)
