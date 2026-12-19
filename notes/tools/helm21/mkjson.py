import json, sys
d = {
 "title": "Put a child's bike helmet on a head form: level, facing forward, chin buckle fastened under the chin",
 "category": "Societal relatability",
 "keywords": ["bike helmet", "chin strap", "side-release buckle", "bimanual", "head form", "hanging straps", "child safety"],
 "instruction": "Put the bike helmet on the head and fasten its chin buckle.",
 "context": ("A child's helmet is put on and buckled before every ride on a bike, scooter or skates, usually by a parent or carer. "
   "Safe Kids Worldwide calls the helmet \"the single most effective safety device available to reduce head injury and death from bicycle crashes\", "
   "and its fit check is what is scored here: \"A helmet should sit on top of the head in a level position\", \"The rim should be one to two "
   "finger-widths above the eyebrows\", \"The helmet straps must always be buckled, but not too tightly.\" The job has three parts that are "
   "handled differently. A light, bulky shell is carried by its rim and lowered over a head it only just fits. Two limp straps, each ending "
   "in half a buckle, hang wherever they come to rest beside the neck and have to be picked up there. Then the two halves are brought "
   "together under the chin, in line, and pushed until the plug's sprung prongs snap into the socket, in a few centimetres of room "
   "between the chin, the neck and the other hand."),
 "setup": ("Cm from the midpoint between the arm bases, x away from the robot, y left; heights above the table. Head, fixed: a white polystyrene "
   "mannequin (wig) head, 28 cm tall, 53.4 cm round at the brow, 15.2 cm wide, with a neck but no shoulders, glued and pinned upright on a wood "
   "block 8.9 by 8.9 by 6.0 cm that is screwed to the table, the head's axis at x 28.0, y 0 (layout B: 28.5, 0.8), facing the robot. Its crown is "
   "34.0 up, its brow line 24.5 up (marked with a pencil line round the head), the underside of its chin 14.5 up and 8.5 in front of its axis. "
   "Stand, fixed: a 13.5 cm length of the same 8.9 cm square post standing on end, its middle at x 24.0, y 24.0 (B: 24.6, 24.6). Helmet, loose: a "
   "child's in-mould bicycle helmet, size S (for heads 49 to 53 cm; the fit ring at its rim let out to clear this head by 2 to 3 mm), 24.5 cm "
   "long, 21.0 wide, 13.0 high, 225 g, with vent slots and a standard side-release chin buckle for 15 mm webbing. It rests on the stand by its "
   "liner, facing the robot like the head, its rim 8 cm above the table. Its side straps are adjusted for this head: under each ear they meet "
   "at a divider 6.6 cm below the rim and 8.8 cm out from the helmet's middle, and from each divider hangs 15 cm of chin strap. The strap on the "
   "robot's left ends in the buckle's socket (3.0 by 2.1 by 0.95 cm), the one on its right in the plug (body 2.2 by 2.1 by 0.95 cm, a middle "
   "guide and two sprung prongs 1.7 cm long). With the helmet on the stand the dividers are 1.5 cm above the table and each chin strap "
   "lies on the table with its buckle half, pointing straight away from the stand (left strap toward +y, right strap toward -y), untwisted. Both arms "
   "start in their rest pose. The README lists the parts to buy and how the head and stand are fixed."),
 "scoring": ("Scored at the end (a ruler, a front and a side photo, the video). 0 unless the helmet rests on the head with both grippers off it "
   "(its middle within 3 cm of the head's axis, grippers 3 cm clear). Then 0.25. 0.5 if it is also level and faces forward: the front rim 0.5 to "
   "4 cm above the brow line, the rim plane within 8 degrees of level, the front within 15 degrees of the face's direction. 0.75 if also the "
   "buckle is latched (plug home in the socket, both prongs sprung out into its windows; in a real trial it does not come apart when the two "
   "straps are pulled) and hangs under the chin (its middle within 3 cm of the head's midline, 0 to 4.5 cm below the chin's underside and within "
   "5 cm of the chin's point front to back), but a strap is twisted more than half a turn between helmet and buckle, or a gripper is within "
   "3 cm of the helmet or the buckle, or they are still moving. 1.0: all of that with neither strap twisted, both grippers 3 cm clear, and "
   "helmet and buckle at rest (under 2 cm/s). The whole trial scores 0 if the helmet or a buckle half ends off the table (5 cm below its top), "
   "or the buckle is fastened with the helmet on backwards (front more than 90 degrees from the face). Doing nothing scores 0."),
 "run_limit": "RUNLIMIT",
 "reset_notes": ("Squeeze the plug's two prongs to open the buckle, put the helmet back on the stand facing the robot, and lay each strap's end "
   "on the table pointing away from the stand, untwisted. Nothing is used up."),
 "fidelity": ("Rigid parts at full size, with contact physics for the helmet on the head and for the buckle: the plug's two prongs slide on "
   "springs and snap into the socket's side windows by contact; nothing latches by rule. Simplified: each chin strap is ten jointed 15 mm "
   "pieces (free to bend, sprung against twist) hanging from a stiff side-strap Y that is part of the helmet; strap length and the fit dial "
   "are not adjustable. Estimates: head and helmet shapes, vents, buckle sizes, its 5 N latching force."),
 "scores": "SCORES",
 "media": "",
}
d["run_limit"] = sys.argv[1] if len(sys.argv) > 1 else "1,600 steps (80 s at 20 Hz)"
d["scores"] = sys.argv[2] if len(sys.argv) > 2 else "Dream-1 run: TBD; demo: TBD"
for k in ("title", "instruction", "context", "setup", "scoring", "fidelity", "scores"):
    print(k, len(d[k]))
json.dump(d, open("task.json", "w"), indent=2, ensure_ascii=False)
