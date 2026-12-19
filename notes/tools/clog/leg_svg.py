"""Draw leg.svg for the clog task: the low-cost jointed doll's working leg, from the kit's own numbers.

    PYTHONPATH=<yam_arena parent> python leg_svg.py <task folder>

Writes <task folder>/leg.svg. Sizes in the drawing are millimetres; 1 mm = 1.5 px.
"""
import sys
from pathlib import Path

task = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(task))
import clogkit as K  # noqa: E402

S = 1.5
mm = lambda m: m * 1000.0
INK, SOFT, FILL, FOAM, WOOD, RED = "#1f2933", "#5f6b76", "#e9edf1", "#f4e3c1", "#d9b98a", "#b42318"
out = []


def line(x1, y1, x2, y2, col=INK, w=1.4, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{w}"{d}/>')


def poly(pts, fill=FILL, col=INK, w=1.4):
    p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    out.append(f'<polygon points="{p}" fill="{fill}" stroke="{col}" stroke-width="{w}" stroke-linejoin="round"/>')


def text(x, y, s, size=12, anchor="start", col=INK, bold=False):
    b = ' font-weight="600"' if bold else ""
    out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{col}"{b}>{s}</text>')


def dim_h(x1, x2, y, label, above=True):
    line(x1, y, x2, y, SOFT, 1)
    for x in (x1, x2):
        line(x, y - 4, x, y + 4, SOFT, 1)
    text((x1 + x2) / 2, y - 5 if above else y + 14, label, 11, "middle", SOFT)


def dim_v(x, y1, y2, label, left=True):
    line(x, y1, x, y2, SOFT, 1)
    for y in (y1, y2):
        line(x - 4, y, x + 4, y, SOFT, 1)
    text(x - 6 if left else x + 6, (y1 + y2) / 2 + 4, label, 11, "end" if left else "start", SOFT)


# ---- view A: side view, robot to the left. Origin: the knee pin. Kit x: toes at negative x (toward the robot). ----------
AX, AY = 370.0, 190.0
X = lambda x_m: AX + mm(x_m) * S
Z = lambda z_m: AY - mm(z_m) * S
SEAT_BELOW = 0.036            # the seat's top is this far below the knee pin (the thighs lie on the seat)
SEAT_FRONT = 0.110            # the seat's front edge is this far behind the knee pin
FLOOR_BELOW = 0.300           # the floor is this far below the knee pin

text(40, 34, "A  Side view of the working (right) leg; the robot is to the left", 14, bold=True)
# thigh tube and seat
poly([(X(0.036), Z(0.040)), (X(K.THIGH), Z(0.044)), (X(K.THIGH), Z(-0.036)), (X(0.036), Z(-0.036))], FOAM)
text(X(0.118), Z(0.004) + 4, "1 thigh tube, fixed", 11, "middle", SOFT)
poly([(X(SEAT_FRONT), Z(-SEAT_BELOW)), (X(SEAT_FRONT + 0.115), Z(-SEAT_BELOW)), (X(SEAT_FRONT + 0.115), Z(-SEAT_BELOW - 0.015)),
      (X(SEAT_FRONT), Z(-SEAT_BELOW - 0.015))], WOOD)
text(X(SEAT_FRONT + 0.004), Z(-SEAT_BELOW - 0.015) + 14, "chair seat", 11, col=SOFT)
# cheeks under the thigh's front end
poly([(X(-0.022), Z(0.030)), (X(0.060), Z(0.030)), (X(0.060), Z(-0.030)), (X(-0.022), Z(-0.030))], WOOD)
text(X(-0.020), Z(0.034) - 4, "2 cheeks (one each side of the leg)", 11, "end", SOFT)
# shank: foam taper over a core
secs = [(z, r) for z, r in K.SHANK_SECTIONS]
poly([(X(-r), Z(z)) for z, r in secs] + [(X(r), Z(z)) for z, r in secs][::-1], FOAM)
core = 0.0105
poly([(X(-core), Z(0.012)), (X(core), Z(0.012)), (X(core), Z(-K.SHANK - 0.010)), (X(-core), Z(-K.SHANK - 0.010))], FILL)
# foot: side profile from the sections (distance from the heel's back, underside, top above the sole)
heel = K.HEEL_BACK
top = [(X(heel - d), Z(K.SOLE + t)) for d, _, u, t in K.FOOT_SECTIONS]
bot = [(X(heel - d), Z(K.SOLE + u)) for d, _, u, t in K.FOOT_SECTIONS]
poly(top + bot[::-1], WOOD)
# pin
out.append(f'<circle cx="{AX}" cy="{AY}" r="6" fill="#fff" stroke="{INK}" stroke-width="1.6"/>')
out.append(f'<circle cx="{AX}" cy="{AY}" r="1.6" fill="{INK}"/>')
text(AX - 150, AY - 30, "3 knee pin (M6 bolt)", 11, col=SOFT)
line(AX - 44, AY - 28, AX - 6, AY - 4, SOFT, 0.8)
text(X(0.050), Z(-0.085), "5 foam sleeve, tapered", 11, col=SOFT)
text(X(0.050), Z(-0.085) + 13, "(widths in the table)", 11, col=SOFT)
text(X(0.050), Z(-0.150), "4 core: 21 mm dowel", 11, col=SOFT)
text(X(-0.110), Z(K.SOLE + 0.062), "6 foot block", 11, "end", SOFT)
# floor
line(X(-0.20), Z(-FLOOR_BELOW), X(0.24), Z(-FLOOR_BELOW), INK, 2.2)
text(X(0.24) + 6, Z(-FLOOR_BELOW) + 4, "floor", 11, col=SOFT)
# swing limits (the foot swings toward the robot when the knee straightens, away and up when it bends back)
import math
L = 150.0
for ang in (-K.KNEE_FREE[0], K.KNEE_FREE[1]):
    a = math.radians(ang)
    s = -1.0 if ang == -K.KNEE_FREE[0] else 1.0
    line(AX, AY, AX + s * math.sin(abs(a)) * L, AY + math.cos(abs(a)) * L, RED, 0.9, "5 3")
text(AX - 62, AY + L + 2, "8 deg forward", 10.5, "end", RED)
text(AX + 150, Z(0.044) - 8, "115 deg back", 10.5, "start", RED)
# dimensions
dim_v(X(0.150), Z(0), Z(K.SOLE), f"{mm(-K.SOLE):.0f} pin to sole", left=False)
dim_v(X(0.215), Z(K.SOLE), Z(-FLOOR_BELOW), f"{mm(FLOOR_BELOW + K.SOLE):.0f} sole above the floor", left=False)
dim_v(X(-0.160), Z(0), Z(-K.SHANK), f"{mm(K.SHANK):.0f} pin to ankle", left=True)
dim_h(X(heel - K.FOOT_L), X(heel), Z(K.SOLE) + 34, f"{mm(K.FOOT_L):.0f} foot", above=False)
dim_h(X(0), X(heel), Z(K.SOLE) + 62, f"{mm(K.HEEL_BACK):.0f} heel behind the shank's axis", above=False)
dim_h(X(0), X(SEAT_FRONT), Z(0.075), f"{mm(SEAT_FRONT):.0f} pin in front of the seat's edge")
dim_v(X(SEAT_FRONT + 0.125), Z(0), Z(-SEAT_BELOW), f"{mm(SEAT_BELOW):.0f}", left=False)

# ---- view B: the sole from below -----------------------------------------------------------------------------------
BX, BY = 900.0, 80.0
text(790, 34, "B  The foot block's sole (toes up the page)", 14, bold=True)
SX = lambda w: BX + mm(w) * S
SY = lambda d: BY + (mm(K.FOOT_L) - mm(d)) * S
rs = [(SX(w), SY(d)) for d, w, _, _ in K.FOOT_SECTIONS]
ls = [(SX(-w), SY(d)) for d, w, _, _ in K.FOOT_SECTIONS]
poly(rs + ls[::-1], WOOD)
line(BX, SY(0) + 10, BX, SY(K.FOOT_L) - 10, SOFT, 0.8, "4 3")
for d, w, u, t in K.FOOT_SECTIONS:
    line(SX(w), SY(d), SX(0.050), SY(d), SOFT, 0.6)
    text(SX(0.052), SY(d) + 4, f"{mm(d):.0f} from heel: {2 * mm(w):.0f} wide, top {mm(t):.0f} above the sole", 10.5, col=SOFT)
out.append(f'<circle cx="{BX}" cy="{SY(K.HEEL_BACK)}" r="{core * 1000 * S:.1f}" fill="none" stroke="{INK}" stroke-width="1" stroke-dasharray="3 2"/>')
text(SX(-0.040), SY(K.HEEL_BACK) + 4, "core", 10.5, "end", SOFT)

# ---- view C: front view -------------------------------------------------------------------------------------------
CX, CY = 940.0, 520.0
text(790, 420, "C  Front view of the knees", 14, bold=True)
FX = lambda y: CX + mm(y) * S
half = K.LEG_GAP / 2
for s, lab in ((-1, "working leg (swings)"), (1, "other leg (fixed, wears a clog)")):
    c = FX(s * half)
    poly([(c - 31 * S, CY), (c + 31 * S, CY), (c + 31 * S, CY + 90), (c - 31 * S, CY + 90)], FOAM)
    if s < 0:
        for off in (-0.040, 0.040):
            x = FX(s * half + off)
            poly([(x - 9, CY - 40), (x + 9, CY - 40), (x + 9, CY + 26), (x - 9, CY + 26)], WOOD)
        line(FX(s * half - 0.056), CY, FX(s * half + 0.056), CY, INK, 2.4)
    text(c, CY + 108, lab, 10.5, "middle", SOFT)
dim_h(FX(-half), FX(half), CY - 56, f"{mm(K.LEG_GAP):.0f} between the knees' middles")
text(790, CY + 140, "Cheeks 62 mm apart inside; a nylon washer each side of the leg.", 11, col=SOFT)

W, H = 1300, 760
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
       f'font-family="Helvetica, Arial, sans-serif">\n<rect width="{W}" height="{H}" fill="#ffffff"/>\n'
       + "\n".join(out) + f'\n<text x="40" y="{H - 16}" font-size="11" fill="{SOFT}">Sizes in millimetres. '
       'A design drawn from the simulated leg\'s own numbers; it has not been built.</text>\n</svg>\n')
(task / "leg.svg").write_text(svg)
print("wrote", task / "leg.svg", len(svg), "bytes")
