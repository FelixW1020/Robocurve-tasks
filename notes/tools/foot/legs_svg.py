"""Draw legs.svg for the footplates task: the low-cost articulated legs, from the kit's own numbers.

    PYTHONPATH=<yam_arena parent> python legs_svg.py <task folder>

Writes <task folder>/legs.svg. Units in the drawing are millimetres; 1 mm = S px.
"""
import sys
from pathlib import Path

task = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(task))
import footkit as K  # noqa: E402

S = 1.0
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


# ---- view A: side view (robot to the left). Origin: knee pin. ---------------------------------------------------------
AX, AY = 330.0, 170.0                      # the knee pin on the page
X = lambda x_m: AX + mm(x_m) * S           # kit x: toes at negative x (toward the robot)
Z = lambda z_m: AY - mm(z_m) * S           # kit z: down is negative

text(40, 34, "A  Side view of one leg (the robot is to the left)", 14, bold=True)
seat_top = -K.KNEE_UP                      # the seat's surface below the pin
seat_front = -K.KNEE_X                     # the seat's front edge behind the pin (kit x positive is toward the chair)
board_t = 0.012
# seat sling and seat board
line(X(seat_front), Z(seat_top), X(seat_front + 0.30), Z(seat_top), INK, 2.2)
text(X(seat_front + 0.31), Z(seat_top) - 6 + 16, "on the wheelchair's seat", 11, col=SOFT)
poly([(X(seat_front), Z(seat_top)), (X(seat_front + 0.30), Z(seat_top)), (X(seat_front + 0.30), Z(seat_top + board_t)),
      (X(seat_front), Z(seat_top + board_t))], WOOD)
# cheek (thigh block): from the board forward past the pin
ck = [(X(seat_front + 0.16), Z(seat_top + board_t)), (X(-0.035), Z(seat_top + board_t)), (X(-0.035), Z(0.035)),
      (X(seat_front + 0.16), Z(0.035))]
poly(ck, WOOD)
text(X(seat_front + 0.10), Z(0.045), "2 cheeks (one each side of the leg)", 11, col=SOFT)
text(X(seat_front + 0.31), Z(seat_top + 0.022), "1 seat board", 11, col=SOFT)
# foam outline of the shank
FOAM_TOP = -0.050                          # the foam starts below the cheeks
secs = [(FOAM_TOP, 0.0519)] + [(z, r) for z, r in K.SHANK_SECTIONS if z < FOAM_TOP]
left = [(X(-r), Z(z)) for z, r in secs]
right = [(X(r), Z(z)) for z, r in secs]
poly(left + right[::-1], FOAM)
# the core tube
core = 0.016
poly([(X(-core), Z(0.02)), (X(core), Z(0.02)), (X(core), Z(-K.SHANK)), (X(-core), Z(-K.SHANK))], FILL)
# the foot: side profile from the sections (distance from the heel's back, underside, top)
heel_x = K.HEEL_BACK
top = [(X(heel_x - d), Z(-K.SOLE_DOWN + t)) for d, _, u, t in K.FOOT_SECTIONS]
bot = [(X(heel_x - d), Z(-K.SOLE_DOWN + u)) for d, _, u, t in K.FOOT_SECTIONS]
poly(top + bot[::-1], WOOD)
# pin
out.append(f'<circle cx="{AX}" cy="{AY}" r="5" fill="#fff" stroke="{INK}" stroke-width="1.6"/>')
out.append(f'<circle cx="{AX}" cy="{AY}" r="1.4" fill="{INK}"/>')
text(AX - 60, AY - 44, "3 knee pin (M8 bolt)", 11, col=SOFT)
line(AX - 12, AY - 40, AX - 3, AY - 6, SOFT, 0.8)
text(X(0.060), Z(-0.12), "5 foam to these", 11, col=SOFT)
text(X(0.060), Z(-0.12) + 13, "widths (table)", 11, col=SOFT)
text(X(0.060), Z(-0.25), "4 core tube (inside)", 11, col=SOFT)
text(X(-0.175), Z(-K.SOLE_DOWN + 0.085), "6 foot block", 11, "end", SOFT)
# balance point
bz = -0.163
line(X(-0.075), Z(bz), X(0.075), Z(bz), RED, 1, "5 3")
text(X(-0.080), Z(bz) + 4, "balance point", 11, "end", RED)
# floor and footplate
floor_z = -(K.SEAT_H + K.KNEE_UP)
line(X(-0.26), Z(floor_z), X(0.40), Z(floor_z), INK, 2.2)
text(X(0.40) + 6, Z(floor_z) + 4, "floor", 11, col=SOFT)
pt = floor_z + K.PLATE_TOP
line(X(-0.24), Z(pt), X(0.06), Z(pt), SOFT, 1.2, "6 3")
text(X(0.065), Z(pt) + 4, "footplate top when down", 11, "start", SOFT)
# dimensions
dim_v(X(0.20), Z(0), Z(-K.SOLE_DOWN), f"{mm(K.SOLE_DOWN):.0f} pin to sole", left=False)
dim_v(X(0.33), Z(0), Z(seat_top), f"{mm(K.KNEE_UP):.0f}", left=False)
dim_v(X(-0.215), Z(0), Z(bz), "163", left=True)
dim_h(X(0), X(seat_front), Z(0.062), f"{mm(seat_front):.0f} pin in front of the seat's edge")
dim_h(X(heel_x - K.FOOT_L), X(heel_x), Z(-K.SOLE_DOWN) + 40, f"{mm(K.FOOT_L):.0f} foot", above=False)
dim_h(X(0), X(heel_x), Z(-K.SOLE_DOWN) + 70, f"{mm(K.HEEL_BACK):.0f} heel behind the tube's axis", above=False)
dim_v(X(0.40), Z(-K.SOLE_DOWN), Z(floor_z), f"{mm(K.SEAT_H + K.KNEE_UP - K.SOLE_DOWN):.0f} sole above the floor", left=False)

# ---- view B: the sole from below -------------------------------------------------------------------------------------
BX, BY = 930.0, 90.0
text(820, 34, "B  The foot block's sole (toes up the page)", 14, bold=True)
SX = lambda w: BX + mm(w) * S
SY = lambda d: BY + (mm(K.FOOT_L) - mm(d)) * S
rs = [(SX(w), SY(d)) for d, w, _, _ in K.FOOT_SECTIONS]
ls = [(SX(-w), SY(d)) for d, w, _, _ in K.FOOT_SECTIONS]
poly(rs + ls[::-1], WOOD)
line(BX, SY(0) + 10, BX, SY(K.FOOT_L) - 10, SOFT, 0.8, "4 3")
for d, w, _, t in K.FOOT_SECTIONS:
    line(SX(w), SY(d), SX(0.060), SY(d), SOFT, 0.6)
    text(SX(0.062), SY(d) + 4, f"{mm(d):.0f} from heel: {2 * mm(w):.0f} wide, {mm(t):.0f} tall", 10.5, col=SOFT)
out.append(f'<circle cx="{BX}" cy="{SY(K.HEEL_BACK)}" r="{core * 1000 * S:.1f}" fill="none" stroke="{INK}" stroke-width="1" stroke-dasharray="3 2"/>')
text(SX(-0.050), SY(K.HEEL_BACK) + 4, "tube", 10.5, "end", SOFT)

# ---- view C: front view of the mounting ------------------------------------------------------------------------------
CX, CY = 1010.0, 560.0
text(820, 420, "C  Front view of the mounting", 14, bold=True)
FX = lambda y: CX + mm(y) * S * 0.9
w2 = K.SEAT_W / 2
poly([(FX(-w2), CY), (FX(w2), CY), (FX(w2), CY + 12 * S * 0.9), (FX(-w2), CY + 12 * S * 0.9)], WOOD)
for s in (-1, 1):
    for off in (-0.029, 0.029):
        x = FX(s * K.KNEE_Y + off)
        poly([(x - 8, CY - 70), (x + 8, CY - 70), (x + 8, CY), (x - 8, CY)], WOOD)
    line(FX(s * K.KNEE_Y - 0.055), CY - 38, FX(s * K.KNEE_Y + 0.055), CY - 38, INK, 2.4)
    poly([(FX(s * K.KNEE_Y) - 18, CY - 52), (FX(s * K.KNEE_Y) + 18, CY - 52), (FX(s * K.KNEE_Y) + 18, CY + 60),
          (FX(s * K.KNEE_Y) - 18, CY + 60)], FILL)
    text(FX(s * K.KNEE_Y), CY + 76, "leg", 10.5, "middle", SOFT)
dim_h(FX(-K.KNEE_Y), FX(K.KNEE_Y), CY - 84, f"{2 * mm(K.KNEE_Y):.0f} between the legs' middles")
dim_h(FX(-w2), FX(w2), CY + 30, f"{mm(K.SEAT_W):.0f} seat board", above=False)
text(820, CY + 110, "Straps (7) go over the board and round the seat rails.", 11, col=SOFT)

W, H = 1300, 800
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
       f'font-family="Helvetica, Arial, sans-serif">\n<rect width="{W}" height="{H}" fill="#ffffff"/>\n'
       + "\n".join(out) + f'\n<text x="40" y="{H - 16}" font-size="11" fill="{SOFT}">Sizes in millimetres. '
       'A design drawn from the simulated leg\'s own numbers; it has not been built.</text>\n</svg>\n')
(task / "legs.svg").write_text(svg)
print("wrote", task / "legs.svg", len(svg), "bytes")
