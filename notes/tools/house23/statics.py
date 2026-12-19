"""2D statics of one A-frame: card P (leans +y, angle ap from vertical) is leaned on by card Q's top edge (angle aq).
Needed friction ratio at the apex contact (edge on face) and at each base, without and with the roof card's half weight on P's top."""
import math
L, W = 88.9, 1.0
def frame(ap, aq, roof=0.0):
    a, b = math.radians(ap), math.radians(aq)
    d = L * math.cos(b) / math.cos(a)              # where Q's top touches P, from P's base
    if d > L: return None
    # P about its base: gravity + roof load at top (vertical) + contact (normal only has a moment)
    N = (0.5 * L * W * math.sin(a) + roof * L * math.sin(a)) / d
    f = (N * math.cos(a + b) - 0.5 * W * math.sin(b)) / math.sin(a + b)   # along P's face, on Q: +N n - f u_p
    # forces on Q from P: N n - f u_p, n = (cos a, -sin a), u_p = (sin a, cos a)
    Fy, Fz = N * math.cos(a) - f * math.sin(a), -N * math.sin(a) - f * math.cos(a)
    baseQ = (-Fy, W - Fz)                          # reaction at Q's base (y, z)
    baseP = (Fy, W + roof + Fz)
    return d, abs(f) / N, abs(baseP[0]) / baseP[1], abs(baseQ[0]) / baseQ[1]
print("ap aq   d(mm)  apex mu  baseP mu baseQ mu | with roof (half a card on P's top): apex baseP baseQ")
for ap, aq in ((20, 20.01), (19, 21), (18, 22), (15, 17), (14, 17), (13, 17), (12, 15), (10, 13), (10, 14), (16, 19), (17, 20)):
    r = frame(ap, aq); r2 = frame(ap, aq, 0.5)
    print(f"{ap:4} {aq:5} {L - r[0]:5.2f}  {r[1]:.3f}    {r[2]:.3f}    {r[3]:.3f}   |  {r2[1]:.3f} {r2[2]:.3f} {r2[3]:.3f}")
