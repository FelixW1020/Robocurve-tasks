import math, sys, time
import numpy as np
import strap2d as S
np.set_printoptions(precision=1, suppress=True)
TUBE = (0.0, 0.0, S.R_TUBE)

def line(a, b, step=0.75):
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = max(1, int(np.linalg.norm(b - a) / step))
    return [a + (b - a) * k / n for k in range(1, n + 1)]

def orbit(rho, phi_a, phi_b, c=(0.0, 0.0), step=0.75):
    n = max(1, int(abs(math.radians(phi_b - phi_a)) * rho / step))
    out = []
    for k in range(1, n + 1):
        p = math.radians(phi_a + (phi_b - phi_a) * k / n)
        out.append(np.array([c[0] + rho * math.sin(p), c[1] + rho * math.cos(p)]))
    return out

def val_torque():
    head = (0.0, 0.0, 0.0); beta = np.zeros(S.N); rb = 4.0
    y = 3.25 + 50.0; z0 = S.STRAP_Z + 0.6 + rb
    for push in (10, 20, 30, 40, 50):
        for p in line((y, z0 - push + 10), (y, z0 - push), 0.5):
            beta = S.relax(head, beta, [(p[0], p[1], rb)])
        r = S.report(head, beta, [(y, z0 - push, rb)])
        print("push", push, "M0 mNm", round(r["M0"], 1), "bar F", r["forces"][0].round(2), "bends", r["bends"][:5])

def run(head, bar_pts, rb, beta=None, H=125.0, tag="", every=40, quiet=False):
    beta = np.zeros(S.N) if beta is None else beta
    worstF = worstM = 0.0
    for k, p in enumerate(bar_pts):
        obs = [TUBE, (p[0], p[1], rb)]
        beta = S.relax(head, beta, obs, floor=-H)
        r = S.report(head, beta, obs, floor=-H)
        F = float(np.linalg.norm(r["forces"][1])); worstF = max(worstF, F); worstM = max(worstM, abs(r["M0"]))
        if not quiet and (k % every == 0 or k == len(bar_pts) - 1):
            P, al = S.chain(head, beta)
            print(f"{tag} {k:4d} bar ({p[0]:6.1f},{p[1]:6.1f}) F {F:5.2f} tubeF {np.linalg.norm(r['forces'][0]):5.2f} M0 {r['M0']:6.1f} tip ({P[-1][0]:6.1f},{P[-1][1]:6.1f}) taildir {math.degrees(al[-1]):7.1f} minz {P[:,1].min():6.1f}")
    return beta, worstF, worstM

def wrap(s_h=80.0, clear=12.0, phi1=250.0, rb=5.0, th0=0.0, up=2.0, quiet=False, c=(0.0, 0.0)):
    head = (-(s_h + 3.25), S.R_TUBE + up + 2.2, math.radians(th0))
    rho = S.R_TUBE + S.T + clear + rb
    phi0 = 25.0
    start = np.array([c[0] + rho * math.sin(math.radians(phi0)), max(c[1] + rho * math.cos(math.radians(phi0)), head[1] + 15.0)])
    pts = line(start + [0, 25.0], start, 1.0)[:0] + [start + [0, 25.0]] + line(start + [0, 25.0], (c[0] + rho * math.sin(math.radians(phi0)), c[1] + rho * math.cos(math.radians(phi0)))) + orbit(rho, phi0, phi1, c)
    beta, wf, wm = run(head, pts, rb, tag=f"clear{clear:.0f}", quiet=quiet)
    return head, beta, pts[-1], wf, wm

def servo(head, beta, bar, rb, H=125.0, gain=0.25, steps=80, past=3.0, show=True, thread=0.0):
    head = list(head)
    obs = [TUBE, (bar[0], bar[1], rb)]
    for k in range(steps):
        P, alpha = S.chain(tuple(head), beta)
        d = np.array([math.cos(alpha[-1]), math.sin(alpha[-1])])
        want_th = alpha[-1] - math.pi / 2
        want = P[-1] + (past + S.HEAD[1] / 2) * d
        dth = (want_th - head[2] + math.pi) % (2 * math.pi) - math.pi
        step = np.array([want[0] - head[0], want[1] - head[1]])
        n = np.linalg.norm(step)
        step = step * min(gain, 2.0 / max(n, 1e-9))
        head[0] += step[0]; head[1] += step[1]
        head[2] += max(-0.04, min(0.04, gain * dth))
        beta = S.relax(tuple(head), beta, obs, floor=-H)
        r = S.report(tuple(head), beta, obs, floor=-H)
        if show and (k % 10 == 0 or k == steps - 1):
            print(f"  servo {k:2d} head ({head[0]:6.1f},{head[1]:6.1f},{math.degrees(head[2]):6.1f}) M0 {r['M0']:6.1f} barF {np.linalg.norm(r['forces'][1]):5.2f} tubeF {np.linalg.norm(r['forces'][0]):5.2f} tip_in_head {r['tip'].round(1)} dir {r['dir'].round(2)}")
    return tuple(head), beta

if __name__ == "__main__":
    t0 = time.time()
    val_torque()
    print("-- tight wrap as run in the simulator (clear 1.5, bar r 4)")
    wrap(s_h=80, clear=1.5, phi1=180, rb=4.0)
    for clear in (10.0, 18.0):
        print(f"-- loose wrap clear {clear}")
        head, beta, bar, wf, wm = wrap(s_h=80, clear=clear, phi1=250)
        print("   worst barF", round(wf, 2), "worst M0", round(wm, 1))
        servo(head, beta, bar, 5.0)
    print("time", round(time.time() - t0, 1))
