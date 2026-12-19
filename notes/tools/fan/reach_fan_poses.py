import sys, math
import numpy as np
sys.path.insert(0, '/Users/felixwang1020/benchmark-tasks/notes/tools')
import fastik as F
np.set_printoptions(precision=2, suppress=True)

def chk(arm, p, R, label):
    r = F.reach(arm, p, R)
    good = F.ok(r, 0.05)
    return ('%s %-34s err %.1f mm rot %.1f room %.2f %s' % (arm[0], label, r[0], r[1], r[2], 'OK' if good else '--')), good, r

def lean(az_deg, lean_deg, closing):
    # approach direction: pointing down tilted lean_deg from vertical toward azimuth az (direction the fingers point horizontally)
    a = math.radians(az_deg); l = math.radians(lean_deg)
    ap = np.array([math.sin(l)*math.cos(a), math.sin(l)*math.sin(a), -math.cos(l)])
    return F.frame(ap, closing)

if __name__ == '__main__':
    for cx in (0.24, 0.27, 0.30):
        print('=== fan centre x', cx)
        # A: right hand top-down over the shaft, heights
        for z in (0.13, 0.15, 0.17):
            oks = []
            for yaw in range(0, 360, 30):
                c = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0)
                s, g, r = chk('right', (cx, 0.0, z), F.frame((0, 0, -1), c), 'top z%.2f yaw%d' % (z, yaw))
                oks.append('%d:%s' % (yaw, 'Y' if g else 'n'))
            print(' right top-down over shaft z', z, ' '.join(oks))
        for z in (0.13, 0.15, 0.17):
            oks = []
            for yaw in range(0, 360, 30):
                c = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0)
                s, g, r = chk('left', (cx, 0.0, z), F.frame((0, 0, -1), c), '')
                oks.append('%d:%s' % (yaw, 'Y' if g else 'n'))
            print(' left  top-down over shaft z', z, ' '.join(oks))
        # B: left hand level pointing -y at blade (cx, +r), closing vertical
        for r_ in (0.08, 0.11, 0.14):
            for z in (0.11, 0.14, 0.17):
                for ln in (90, 75, 60):
                    s, g, r = chk('left', (cx, r_, z), lean(-90, ln, (0, 0, 1) if ln == 90 else (1, 0, 0)), 'blade r%.2f z%.2f lean%d' % (r_, z, ln))
                    if ln in (90, 60): print('  ', s)
        # C: right hand level pointing +y at rim (cx, -0.17)
        for z in (0.105, 0.14, 0.18):
            for ln in (90, 80):
                s, g, r = chk('right', (cx, -0.17, z), lean(90, ln, (0, 0, 1)), 'rim -y z%.3f lean%d' % (z, ln)); print('  ', s)
        # D: clip presses: near clip (cx-0.17, 0), fingertip down
        for arm in ('right', 'left'):
            for ln in (0, 30):
                s, g, r = chk(arm, (cx - 0.17, 0.0, 0.105 + 0.013), lean(0, ln, (0, 1, 0)), 'near clip lean%d' % ln); print('  ', s)
        s, g, r = chk('right', (cx, -0.17, 0.118), lean(90, 20, (1, 0, 0)), 'right clip'); print('  ', s)
        s, g, r = chk('left', (cx, 0.17, 0.118), lean(-90, 20, (1, 0, 0)), 'left clip'); print('  ', s)
