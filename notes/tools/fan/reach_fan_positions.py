import sys, math
import numpy as np
sys.path.insert(0, '/Users/felixwang1020/benchmark-tasks/notes/tools')
import fastik as F
from reach_fan_poses import lean

def okr(arm, p, R, room=0.06):
    r = F.reach(arm, p, R)
    return F.ok(r, room)

if __name__ == '__main__':
    Rr = 0.162
    for (cx, cy) in ((0.24, 0.0), (0.24, -0.08), (0.24, -0.14), (0.20, -0.10), (0.28, -0.12)):
        print('=== centre', cx, cy)
        for z in (0.165, 0.185):
            yaws = [y for y in range(0, 360, 30) if okr('right', (cx, cy, z), F.frame((0, 0, -1), (math.cos(math.radians(y)), math.sin(math.radians(y)), 0)))]
            print('  right top-down z%.3f yaws ok:' % z, yaws)
        # right level rim hold, azimuths 225..285, z 0.16/0.175, lean 90 only, both closing signs
        for z in (0.160, 0.175):
            row = []
            for al in range(210, 300, 15):
                a = math.radians(al)
                p = (cx + Rr * math.cos(a), cy + Rr * math.sin(a), z)
                g = any(okr('right', p, lean(al + 180, 90, c)) for c in ((0, 0, 1), (0, 0, -1)))
                row.append('%d:%s' % (al, 'Y' if g else 'n'))
            print('  right level rim z%.3f' % z, ' '.join(row))
        # left hand holding a blade: tangential approach at rho 0.09, lean 68, at blade azimuths 60..150; tool z 0.17
        for z in (0.150, 0.175):
            row = []
            for al in range(45, 181, 15):
                a = math.radians(al)
                p = (cx + 0.09 * math.cos(a), cy + 0.09 * math.sin(a), z)
                res = []
                for sgn in (1, -1):          # approach along +tangent or -tangent
                    t_az = al + 90 * sgn
                    ap = np.array([math.cos(math.radians(t_az)) * math.cos(math.radians(22)), math.sin(math.radians(t_az)) * math.cos(math.radians(22)), -math.sin(math.radians(22))])
                    rad = np.array([math.cos(a), math.sin(a), 0.0])
                    n = np.cross(ap, rad)      # plate normal: closing axis
                    for c in (n, -n):
                        if okr('left', p, F.frame(ap, c)):
                            res.append('+' if sgn > 0 else '-'); break
                row.append('%d:%s' % (al, ''.join(res) or 'n'))
            print('  left blade hold z%.3f' % z, ' '.join(row))
