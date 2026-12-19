import sys, math
import numpy as np
sys.path.insert(0, '/Users/felixwang1020/benchmark-tasks/notes/tools')
import fastik as F
from reach_fan_poses import lean

if __name__ == '__main__':
    R = 0.17
    for cx in (0.24, 0.27, 0.30):
        print('=== fan centre x', cx, ' level hand pointing at the centre, closing vertical; rows: rim azimuth (0 = +x far side, 180 = near side, 90 = +y left)')
        for arm in ('left', 'right'):
            for z in (0.105, 0.15, 0.19):
                row = []
                for az in range(90, 271, 15) if arm == 'left' else range(90, 271, 15):
                    a = math.radians(az)
                    p = (cx + R * math.cos(a), R * math.sin(a), z)
                    best = None
                    for ln in (90, 80, 70):
                        r = F.reach(arm, p, lean(az + 180, ln, (0, 0, 1)))
                        if F.ok(r, 0.05):
                            best = ln; break
                    row.append('%d:%s' % (az, best if best else '--'))
                print(' ', arm[0], 'z%.3f' % z, ' '.join(row))
