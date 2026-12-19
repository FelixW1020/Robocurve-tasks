"""Write task.json from the task module's own numbers.  python mkjson.py <task dir> "<scores text>" """
import json, math, os, sys
import numpy as np
from yam_arena import task_file

td = sys.argv[1]; scores = sys.argv[2]
MEDIA = json.load(open(os.path.join(td, "task.json"))).get("media", "") if os.path.exists(os.path.join(td, "task.json")) else ""
def load(lot):
    os.environ["HONE_LOT"] = lot
    return task_file.load(os.path.join(td, "task.py")).module
A = load("A"); K = A.K
def nums(T):
    kp, _ = T.knife_start(); sp, sq = T.steel_start(); rs = K._rotation(sq)
    c = lambda v: round(100 * float(v) + 1e-6, 1)
    return dict(bx0=c(T.BOARD_RECT[0]), bx1=c(T.BOARD_RECT[1]), by0=c(T.BOARD_RECT[2]), by1=c(T.BOARD_RECT[3]), px=c(T.PAD_XY[0]), py=c(T.PAD_XY[1]),
                sx=c(T.SCALE_MID[0]), sy=c(T.SCALE_MID[1]), kx=c(T.KNIFE_EDGE_X), ky=c(kp[1]), kt=c(kp[1] + K.BL), kh=c(kp[1] - K.HL),
                tx=c(sp[0]), ty=c(sp[1]), he=[c(v) for v in (sp + rs @ [K.ROD_L + K.GUARD_T + K.S_HANDLE, 0, 0])[:2]], turn=round(math.degrees(T.STEEL_TURN) + 90))
a = nums(A); B = load("B"); b = nums(B)
top = round(100 * A.BOARD_TOP, 1)
setup = (
    f"Cm from the midpoint between the arm bases, x away from the robot, y left; heights above the table, which stands in for a kitchen counter. "
    f"Bench scale: a 6 kg scale reading to 2 g (Adam Equipment CPWplus 6), base and pan 30 x 30 x 5 cm, standing on the table, centred at ({a['sx']}, {a['sy']}); its display is a separate indicator on a cable, stood in the camera's view. "
    f"Cutting board: brown polyethylene, 30.5 x 45.7 x 1.27 cm (12 x 18 x 1/2 in), about 1.5 kg, lying on the scale's pan, long side across; near edge at x {a['bx0']}, right edge at y {a['by0']}; top {top} up. The scale is tared with the bare board on it. "
    f"Pad: a green non-slip mat 8 x 8 cm, 3 mm thick, on the board, centred at ({a['px']}, {a['py']}). "
    f"Knife: an 8 in chef's knife (Victorinox Fibrox 5.2063.20; blade 20 cm, 5.3 cm high at the heel; moulded handle 14 cm long, 2 cm thick; 181 g) lying flat on the board, blade pointing left, cutting edge away from the robot along x {a['kx']}, heel at y {a['ky']}, tip at y {a['kt']}; its handle hangs over the board's right edge, ending at y {a['kh']}. "
    f"Steel: a 10 in round honing steel (Victorinox 7.8991.32; rod 25.9 cm long, about 1.1 cm thick; oval finger guard 5.3 x 4.1 cm; handle 12.5 cm; 275 g) lying across the board, pointing right: tip on the board at ({a['tx']}, {a['ty']}), the flat of its guard on the board 0.6 cm in from the left edge, handle over that edge and past the table's own edge (y 65), ending at ({a['he'][0]}, {a['he'][1]}). "
    f"Contact lamp (real rig only, not simulated): an LED, a 3 V coin cell and a 100 ohm resistor in series on two thin limp leads, one clipped to the blade's spine in front of the handle and one to the rod just below the guard; it is lit while steel touches steel, and stands in the camera's view. "
    f"Both arms start in their ready pose. "
    f"Layout B (HONE_LOT=B): board near edge x {b['bx0']}, right edge y {b['by0']}; scale ({b['sx']}, {b['sy']}); pad ({b['px']}, {b['py']}); knife edge along x {b['kx']}, heel y {b['ky']}; steel turned {b['turn']} degrees, tip at ({b['tx']}, {b['ty']}), handle end ({b['he'][0]}, {b['he'][1]}).")
scoring = (
    "From the video, the contact lamp, a side photo and the scale's indicator. The edge is on the steel while blade and rod are pressed together: in simulation, a reported contact force of 0.02 N or more between them; on a real rig, the lamp lit. Being near the rod is not contact. "
    "A stroke is one unbroken spell of contact, ended by the first break (0.05 s). It is valid if the contact begins within 3 cm of the heel and ends within 3 cm of the tip, "
    "moving toward the tip and down the steel in time order (never more than 1.5 cm back toward the heel or back up the steel) and ending at least 5 cm lower on the steel than it began, edge leading; "
    "the blade's face stays 10 to 25 degrees off the steel's surface where they touch, on one face; the steel stands within 15 degrees of upright with its tip on the pad; "
    "and the scale never reads more than 30 g above its reading just before the stroke. A valid stroke is counted if it is on the other face from the last one counted. "
    "0.25: two counted strokes. 0.5: eight. 0.75: eight, and at the end the knife lies flat on the board and the steel lies on the board. "
    "1.0: also the knife's edge is not turned toward the robot, both grippers are 3 cm clear of both, and both are at rest (under 2 cm/s and 0.5 rad/s). "
    "The whole trial scores 0 if, while the steel stands on the pad, the blade comes within 2 cm of the gripper holding it or passes above its guard; "
    "if the edge is on the steel at more than 30 degrees for 0.15 s; or if the scale rises 90 g during a stroke. Doing nothing scores 0.")
context = (
    "Cooks hone their knives daily: a culinary school's guide says \"You should hone a knife before or after each use to keep the blade straight\". "
    "O*NET counts 1,417,500 restaurant cooks (\"Carve and trim meats such as beef, veal, ham, pork, and lamb for hot or cold service, or for sandwiches.\") and 908,500 food preparation workers. "
    "The method scored is the one taught to beginners: \"plant the tip straight down onto a cutting board\"; \"Hold blade at 15-degree angle away from steel\"; "
    "\"Maintaining light, consistent pressure ... slide blade down length of steel in sweeping motion, pulling knife toward your body so that entire edge of blade makes contact with steel\"; "
    "\"Four or five strokes on each side\". One hand holds a 40 cm steel upright on its tip while the other draws a 20 cm blade down it at a held angle, lightly, "
    "without the edge leaving the rod or biting into it. A steel only straightens the edge, so the stroke itself is scored, with a scale under the board for pressure.")
fidelity = (
    "Rigid parts at full size; real contact. Knife and steel are held by pad friction: at most GRIPTEXT "
    "(real gripper: about 40 N). Rod a capsule, blade a wedge of boxes. Contact is PhysX's reported knife-on-steel force. "
    "Scale: the board on a 10 N/mm spring, tared. Sourced: knife, steel, board, scale sizes. Estimates: rod thickness, handles, "
    "balance points, friction; the 30 g limit and 90 g void (not calibrated). Lamp not simulated. Not tried on a physical rig.").replace("GRIPTEXT", sys.argv[3] if len(sys.argv) > 3 else "40 N a finger")
j = {"title": "Hone a chef's knife on a steel: heel-to-tip strokes at 15 to 20 degrees, light pressure, alternating sides",
     "category": "Impact on jobs",
     "keywords": ["bimanual", "tool use", "knife honing", "honing steel", "contact-rich", "force control", "kitchen", "food preparation"],
     "instruction": A.INSTRUCTION, "context": context, "setup": setup, "scoring": scoring,
     "run_limit": "2,800 steps (140 s at 20 Hz)",
     "reset_notes": "Lay the knife and the steel back on their marks, check the lamp's two clips and leads, and tare the scale with the bare board on it. Nothing is used up: a steel takes no metal off the edge.",
     "fidelity": fidelity, "scores": scores, "media": MEDIA}
json.dump(j, open(os.path.join(td, "task.json"), "w"), indent=2, ensure_ascii=False)
print({k: len(v) for k, v in j.items() if isinstance(v, str)})
