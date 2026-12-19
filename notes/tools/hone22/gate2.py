"""Scan: where can the steel stand so that the left hand can hold its handle upright and the right hand can make both strokes?"""
import math, sys, itertools
import numpy as np
sys.path.insert(0, "/Users/felixwang1020/benchmark-tasks/notes/tools")
import fastik as F

def rot(axis, a):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * (k @ k)

def good(arm, p, R, room=0.05):
    r = F.reach(arm, p, R)
    return (r[0] < 1.0 and r[1] < 1.0 and r[2] >= room), r

if __name__ == "__main__":
    BASE_Z = 0.030
    print("LEFT hold: approach direction (deg from -y toward +x), height -> positions OK")
    for zs in (0.30, 0.33, 0.36):
        for ang in (0, 30, 60, 90):
            a = math.radians(ang)
            ap = (math.sin(a), -math.cos(a), 0.0)
            for closing_h in (True, False):
                cl = (math.cos(a), math.sin(a), 0.0) if closing_h else (0, 0, 1)
                R = F.frame(ap, cl)
                oks = []
                for xs, ys in itertools.product((0.30, 0.36, 0.42, 0.48), (-0.05, 0.05, 0.15)):
                    g, r = good("left", (xs, ys, zs), R)
                    if g: oks.append((xs, ys, round(r[2], 2)))
                print(f"  z {zs} approach {ang:2d} closing {'horiz' if closing_h else 'vert '}: {oks}")
    print("RIGHT strokes: knife direction phi (deg from +x toward +y), pitch (tip up), steel pos -> OK for both rolls at start/mid/end")
    for phi, pitch in itertools.product((0, 30, 45, 60), (0, 12)):
        f = math.radians(phi); pt = math.radians(pitch)
        d = np.array([math.cos(f) * math.cos(pt), math.sin(f) * math.cos(pt), math.sin(pt)])
        side = np.array([-math.sin(f), math.cos(f), 0.0])            # knife's left
        for xs, ys in itertools.product((0.30, 0.36, 0.42, 0.48), (-0.05, 0.05, 0.15)):
            res = []
            for th in (73, 107):
                # flat knife: approach d, closing = d x side (up-ish); roll about d
                R0 = F.frame(d, np.cross(d, side))
                R = rot(d, math.radians(th)) @ R0
                off = (1 if th < 90 else -1) * 0.012 * side
                for back, zc in ((0.09, BASE_Z + 0.23), (0.18, BASE_Z + 0.16), (0.27, BASE_Z + 0.085)):
                    # hand's tool point: back along -d (horizontal part) from the steel, height from contact height
                    dh = np.array([d[0], d[1], 0.0]) / np.linalg.norm(d[:2])
                    p = np.array([xs, ys, 0.0]) - back * dh + off + np.array([0, 0, zc + 0.036 - back * math.tan(pt) * 0 ])
                    g, r = good("right", p, R)
                    res.append(g)
            tag = "".join("1" if g else "0" for g in res)
            if all(res): print(f"  phi {phi:2d} pitch {pitch:2d} steel ({xs}, {ys}): ALL OK")
            elif sum(res) >= 5: print(f"  phi {phi:2d} pitch {pitch:2d} steel ({xs}, {ys}): {tag}")
