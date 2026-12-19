"""Dry run of the fan demo on the Mac: the whole plan with ideal tracking, IK errors, joint steps, the two arms'
closest approach (real collision meshes) and the lowest arm point above the table."""
import math, os, sys
import numpy as np
TASK = "/Users/felixwang1020/wt-fan/tasks/put-a-table-fan-back-together"
sys.path.insert(0, TASK)
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools/clog")
from yam_arena import station, task_file, ik


def main(lot, mode, upto="clips", geo=True):
    os.environ["FAN_LOT"] = lot
    T = task_file.load(TASK + "/task.py").module
    import importlib, demo as D
    importlib.reload(D)
    if geo:
        import armgeo as G
    left, right = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
    D.TOOL["left"], D.TOOL["right"] = left.pos.copy(), right.pos.copy()
    steps, worst = 0, {"left": 0.0, "right": 0.0}
    prev = {"left": left.q.copy(), "right": right.q.copy()}
    near, low, where, lowwhere = 9.0, 9.0, None, None
    marks = []
    K = T.K
    fan = np.array([T.LAYOUT["fan"][0], T.LAYOUT["fan"][1], T.TOP + T.FAN_TOWEL[2]])
    prof = [(0.0, K.BADGE_Z[1]), (K.BADGE_R, K.BADGE_Z[1]), (K.DOME[2][0], K.DOME[2][1]), (K.DOME[1][0], K.DOME[1][1]),
            (K.DOME[0][0], K.DOME[0][1]), (K.RIM_IN + 0.0045, K.BAND_Z), (K.RIM_IN + 0.0046, K.GRILLE_T), (K.RIM_OUT, K.GRILLE_T)]
    env_from = int(os.environ.get("FAN_ENV_FROM", "-1"))       # check the arms against the assembled fan from this step on
    env_near, env_where, env_log = 9.0, None, []

    def outside(p):
        """How far a point is outside the assembled fan (rear rim and front grille): metres, negative inside."""
        d = p - fan
        rho, h = float(np.hypot(d[0], d[1])), float(d[2]) - K.GRILLE_SEAT
        if rho >= K.RIM_OUT:
            return max(rho - K.RIM_OUT, h - K.GRILLE_T) if h > K.GRILLE_T else rho - K.RIM_OUT
        top = np.interp(rho, [a for a, _ in prof], [b for _, b in prof])
        return h - float(top)
    try:
        for _ in D.script(T, left, right, mode, idle_s=5.0, upto=upto):
            steps += 1
            for h in (left, right):
                D.TOOL[h.name] = h.pos.copy()                # ideal tracking
                step = float(np.abs(h.q - prev[h.name]).max())
                if step > worst[h.name]:
                    worst[h.name] = step
                    marks.append((steps, h.name, round(math.degrees(step), 1)))
                prev[h.name] = h.q.copy()
            if geo and steps % 4 == 0:
                pl = G.arm_points("left", left.q, left.grip); pr = G.arm_points("right", right.q, right.grip)
                d = G.closest(pl, pr)
                if d[0] < near:
                    near, where = d[0], (steps, d[1], d[2])
                lz = min(float(v[:, 2].min()) for v in list(pl.values()) + list(pr.values())) - T.TOP
                if lz < low:
                    low, lowwhere = lz, steps
                if env_from >= 0 and steps >= env_from:
                    for arm, pts in (("left", pl), ("right", pr)):
                        for link, v in pts.items():
                            dmin = min(outside(p) for p in v[:: max(1, len(v) // 400)])
                            if dmin < env_near:
                                env_near, env_where = dmin, (steps, arm, link)
                            if dmin < 0.004:
                                env_log.append((steps, arm, link, round(1000 * dmin, 1)))
    except Exception as e:
        import traceback; traceback.print_exc()
        print(f"  FAILED at step {steps}: {e!r}")
    print(f"lot {lot} {mode} upto {upto}: {steps} steps ({steps/20:.1f} s)")
    for h in (left, right):
        print(f"  {h.name}: worst IK {h.worst_mm:.2f} mm {h.worst_deg:.2f} deg, biggest joint step {math.degrees(worst[h.name]):.1f} deg")
    print("  biggest steps:", marks[-4:])
    if geo:
        print(f"  arms closest {1000*near:.0f} mm at {where}; lowest arm point {1000*low:.0f} mm above the table at step {lowwhere}")
        if env_from >= 0:
            print(f"  nearest to the assembled fan {1000*env_near:.0f} mm at {env_where}")
            seen = {}
            for st, arm, link, d in env_log:
                k = (arm, link, st // 20)
                seen[k] = min(seen.get(k, 99), d)
            print("  within 4 mm:", [(k[2] * 20, k[0], k[1], v) for k, v in sorted(seen.items(), key=lambda kv: kv[0][2])][:40])


if __name__ == "__main__":
    lots = [a for a in sys.argv[1:] if a in ("A", "B")] or ["A"]
    upto = next((a for a in sys.argv[1:] if a in ("blade", "cap", "grille", "clips")), "clips")
    modes = [a for a in sys.argv[1:] if a in ("full", "offpin", "nohold", "noclips")] or ["full"]
    for lot in lots:
        for mode in modes:
            main(lot, mode, upto, geo="nogeo" not in sys.argv)
