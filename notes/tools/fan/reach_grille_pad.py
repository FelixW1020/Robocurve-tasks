import sys, math
import numpy as np
sys.path.insert(0, '/Users/felixwang1020/benchmark-tasks/notes/tools')
import fastik as F
from reach_fan_poses import lean

def best(arm, p, az_point, leans=(90, 80, 70), room=0.06):
    for ln in leans:
        for c in ((0, 0, 1), (0, 0, -1)):
            r = F.reach(arm, p, lean(az_point, ln, c))
            if F.ok(r, room):
                return ln, c[2], r
    return None

if __name__ == '__main__':
    R = 0.162
    print('GRILLE on a 3.5 cm pad: right hand level at rim point azimuth beta (hand points at pad centre), z 0.040')
    for px in (0.20, 0.26, 0.32):
        for py in (-0.36, -0.42, -0.48):
            row = []
            for b in range(0, 360, 15):
                a = math.radians(b)
                p = (px + R * math.cos(a), py + R * math.sin(a), 0.040)
                g = best('right', p, b + 180)
                # also needs a lift to z 0.20
                g2 = best('right', (p[0], p[1], 0.20), b + 180) if g else None
                row.append('%d:%s' % (b, ('%d%s' % (g[0], '+' if g2 else '')) if g else '--'))
            print(' pad (%.2f, %.2f): ' % (px, py), ' '.join(x for x in row if '--' not in x))
    print('FAN side (centre 0.27, 0), rim azimuth alpha, z 0.125 / 0.16 / 0.20, right hand')
    for z in (0.125, 0.16, 0.20):
        row = []
        for al in range(150, 300, 15):
            a = math.radians(al)
            g = best('right', (0.27 + R * math.cos(a), R * math.sin(a), z), al + 180)
            row.append('%d:%s' % (al, g[0] if g else '--'))
        print('  z%.3f ' % z, ' '.join(row))
