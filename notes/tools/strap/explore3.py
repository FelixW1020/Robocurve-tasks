import math, sys, time
import numpy as np
import strap2d as S
from explore2 import TUBE, line, orbit, run
np.set_printoptions(precision=1, suppress=True)

def wrap(s_h, clear, phi1, rb=5.0, up=2.0):
    head = (-(s_h + 3.25), S.R_TUBE + up + 2.2, 0.0)
    rho = S.R_TUBE + S.T + clear + rb
    phi0 = 25.0
    a = np.array([rho * math.sin(math.radians(phi0)), rho * math.cos(math.radians(phi0))])
    top = np.array([a[0], max(a[1], head[1] + 12.0) + 20.0])
    pts = [top] + line(top, a) + orbit(rho, phi0, phi1)
    beta, wf, wm = run(head, pts, rb, quiet=True)
    return head, beta, pts[-1], wf, wm

def servo(head, beta, bar, rb, H=125.0, steps=140, past=3.0, show=True, tag=""):
    head = list(head)
    obs = [TUBE, (bar[0], bar[1], rb)]
    worstM = worstF = 0.0
    for k in range(steps):
        P, alpha = S.chain(tuple(head), beta)
        d = np.array([math.cos(alpha[-1]), math.sin(alpha[-1])])
        want_th = alpha[-1] - math.pi / 2
        want = P[-1] + (past + S.HEAD[1] / 2) * d
        dth = (want_th - head[2] + math.pi) % (2 * math.pi) - math.pi
        step = np.array([want[0] - head[0], want[1] - head[1]])
        n = float(np.linalg.norm(step))
        step = step * min(0.3, 1.5 / max(n, 1e-9))
        head[0] += step[0]; head[1] += step[1]
        head[2] += max(-0.03, min(0.03, 0.3 * dth))
        beta = S.relax(tuple(head), beta, obs, floor=-H)
        r = S.report(tuple(head), beta, obs, floor=-H)
        F = float(np.linalg.norm(r["forces"][1])); worstF = max(worstF, F); worstM = max(worstM, abs(r["M0"]))
        if F == 0.0 and k > 3 and float(np.linalg.norm(r["forces"][0])) == 0.0 and abs(r["M0"]) < 0.5:
            print(f"  {tag} servo {k}: strap came off the pusher"); return None
        if show and (k % 20 == 0 or k == steps - 1):
            print(f"  {tag} servo {k:3d} head ({head[0]:6.1f},{head[1]:6.1f},{math.degrees(head[2]):6.1f}) M0 {r['M0']:6.1f} barF {F:5.2f} tubeF {np.linalg.norm(r['forces'][0]):5.2f} tip_in_head {r['tip'].round(1)} dir {r['dir'].round(2)} err {n:5.1f} dth {math.degrees(dth):6.1f}")
        if n < 0.3 and abs(dth) < 0.02:
            print(f"  {tag} servo converged at {k}: head ({head[0]:.1f},{head[1]:.1f},{math.degrees(head[2]):.1f}) M0 {r['M0']:.1f} barF {F:.2f} worstM {worstM:.1f} worstF {worstF:.2f} tip_in_head {r['tip'].round(1)}")
            return tuple(head), beta
    return None

if __name__ == "__main__":
    t0 = time.time()
    for s_h in (60.0, 80.0, 100.0):
        for clear in (10.0, 16.0):
            for phi1 in (170.0, 195.0, 215.0):
                head, beta, bar, wf, wm = wrap(s_h, clear, phi1)
                P, al = S.chain(head, beta)
                r = S.report(head, beta, [TUBE, (bar[0], bar[1], 5.0)], floor=-125)
                F = float(np.linalg.norm(r["forces"][1]))
                tag = f"s_h {s_h:.0f} clear {clear:.0f} phi1 {phi1:.0f}"
                print(f"{tag}: wrap worstF {wf:.2f} worstM {wm:.1f}; now barF {F:.2f} tip ({P[-1][0]:.0f},{P[-1][1]:.0f}) taildir {math.degrees(al[-1]):.0f} minz {P[:,1].min():.0f}")
                if F > 0:
                    servo(head, beta, bar, 5.0, tag=tag, show=False)
    print("time", round(time.time() - t0, 1))
