# Put a nasal cannula on a care manikin

A life-size training head stands on the table, facing the robot. In front of it, on a length of board, lies an adult
nasal cannula: the nosepiece with its two prongs in the middle, the two head tubes running out over the board's ends
and folded back to the junction, and the slide on both tubes next to the junction. The instruction is "@INSTRUCTION@"

Everything is at full size. The supply tube is not connected; fitting it to the oxygen source is a different job.

## Why it matters

Category: Other (oxygen therapy). "More than 1.5 million adults in the United States use supplemental oxygen for a
variety of respiratory disorders to improve their quality of life and prolong survival" (American Thoracic Society
workshop report, 2018). Most of them take it through a nasal cannula, and someone has to put it on: the person
themselves, a carer, or a nurse. A nursing skills checklist has the step in one line: "When using a nasal cannula,
place the prongs into the patient's nares and fit the tubing around their ears." A maker's user guide gives all of it:
"Position the nasal cannula with the nasal prongs facing upward and curved toward the face." "Insert the two prongs
into the nostrils". "Wrap the headset loop up and over both ears". "Squeeze the sides of the bolo and glide the bolo up
under the chin or until snug around your head". "Leave enough space to fit at least two fingers between the bolo and
the chin". An emergency care lab manual says the same of the last step: "Slide the chin adjustment snug but not tight
under the patient's chin".

## What the task asks of a robot

- **Limp tubing.** The loop is 4 mm tubing that hangs under its own weight. Nothing stays where it is put unless
  something holds it: the prongs drop out of the nose as soon as nobody holds the loop and the slide is still down
  (see the control runs).
- **Two hands with different jobs.** The cannula is carried to the face by both tubes, held taut between the hands.
  One hand then has to keep it in place by its tube while the other brings the slide up.
- **Working round a head.** The tubes go back along both sides of the head, over the tops of the ears inside the
  pinnae and down behind them, close to the face and without pushing on it.
- **Stopping short.** The slide has to end under the chin with room for two fingers. Drawn up hard it scores 0.

The demo below is one way to do it with two parallel grippers. The task does not claim it is the only way.

## Files

| File | What it is |
|---|---|
| `task.py` | the scene, the instruction and the scoring rule |
| `cannkit.py` | the head, the board and the cannula: shapes, the tube chains, the slide |
| `demo.py` | the scripted demo and the control runs |
| `test_scoring.py` | @TESTS@ offline checks of the geometry and the scoring rule |
| `task.json` | the task's details for the board |

## Run a trial

    inspect-robots run --embodiment yam_arena --policy dream \
      -E task=task.py -E object_jitter=0 -E control_hz=20 -E cam_width=320 -E cam_height=176 \
      --instruction "@INSTRUCTION@" \
      --scorer task_score --max-steps @LIMIT@

## Scripted demo

    python demo.py task.py out_dir                  # the whole job
    python demo.py task.py out_dir --mode still     # control: nothing moves
@DEMO_MODES@

What the demo does:

@DEMO_STEPS@

The demo is open loop. It reads nothing about the cannula or the head from the simulator. The only readings it uses
are the arms' own joint positions: to correct a hand's sag, to note where each hand closed on its tube, and to stop a
hand that a taut tube is holding back.

@DEMO_LIMITS@

## Scoring

Scored once, at the end of the trial, from where things are then. A ruler, a photo from the front and from each side,
and two fingers are enough.

| Score | What is true at the end |
|---|---|
| 1.0 | Prongs in; both tubes over their ears; the slide under the chin, its top @S0@ to @S1@ mm below the chin's underside and within @MID@ cm of the midline; both grippers at least @CLEAR@ cm from the cannula; nothing moving. |
| 0.75 | Prongs in and both tubes over their ears, but the slide is not there yet, or a gripper is still at the cannula, or something still moves. |
| 0.5 | Prongs in and one tube over its ear. |
| 0.25 | Prongs in, no tube over an ear (for example the cannula still held at the face). |
| 0 | The prongs are not in both nostrils at the end, wherever the tubes are; or the slide is drawn up closer than @S0@ mm to the chin; or part of the cannula is off the table. |

- **Prongs in:** both prong tips are inside the nostrils, at least @DEPTH@ mm up (on a real head: no prong visible
  below the nose from the front, checked with a ruler's edge held under the nose), and the prongs point up into the nose,
  within @UP@ degrees of straight up.
- **A tube over an ear:** the tube lies on top of the ear's root, inside the pinna, and runs down behind the ear
  (a side photo shows it; a tube lying over the outside of the pinna, or only laid on top, does not count).
- **The slide:** measured with a ruler from the chin's underside to the slide's top. @S0@ mm is two fingers laid
  flat (the maker's "at least two fingers"); @S1@ mm is three. A slide closer than that is too tight and voids the
  trial; a slide lower than that leaves the cannula loose and earns 0.75.

## Verification

Scores are read from each run's `result.json` (the scorer's own report at the end of the run).

@RESULTS@

## Runtime and seeds

@RUNTIME@ Nothing is random: `object_jitter=0`, no seeds.

## Getting the real parts

| Part | What to buy | What its listing gives | What it does not give |
|---|---|---|---|
| Cannula | An adult nasal cannula with curved prongs, an over-ear loop and a slide, 2.1 m (7 ft) supply tube: for example Intersurgical 1165001, or a Salter-Style 1600-series | type, prong shape, supply tube length ("Adult, nasal cannula with curved prongs and tube 2.1 m"; "Over-ear design"; "Non-slip toggle") | prong size and spacing, tube diameter, loop length, slide size |
| Head | A life-size male display head in PVC on its own base, for example the listing "Men Mannequin Head PVC Display Stand Durable Styling for Game Console, Hats, Jewellery 13.4inch Tall Gloss White" (or an airway or CPR trainer head with open nasal passages) | "Height approx. 34cm/13.4inch, head circumference approx. 56cm/22inch"; "Mannequin Head made of PVC"; "stable base and mount hole"; "great for displaying hats, scarf, jewelry ,Headset,and showcase items" | ear and nostril sizes and places; whether the nostrils are open |
| Board | A 40 cm length of 2x8 lumber (38 x 184 mm actual) | standard lumber size | |
| Mount | A 30 x 30 cm piece of 18 mm plywood; a bolt through the head's mount hole, or two wood screws or a strap; two clamps | | |
| Clip | A small spring clip (a bulldog clip or a tubing clip) screwed to the board | | |

No maker or seller we could reach publishes the sizes in the last column, so every one of them in `cannkit.py` is an
estimate. The simulated head is 31.2 cm tall on its neck and about 53 cm round at the brow; the listed head is 34 cm
and 56 cm. The task depends on four things on the head, none of which a listing gives: nostrils a prong can enter, an
ear root a tube can lie on, a pinna standing off the head behind it, and a chin with room under it. A display head's
nostrils are moulded shut: open each with an 8 mm drill bit, 10 mm deep, straight up from the nose's underside (or use
a trainer head with open nasal passages).
Measure the bought parts before the first trial:

| Measure with a ruler or calipers | The simulation assumes | The task is unchanged within | If it is outside |
|---|---|---|---|
| Prong spacing, centre to centre | 15 mm | 13 to 17 mm, and equal to the head's nostril spacing within 2 mm | use the cannula size that matches the head (adult or paediatric) |
| Prong length beyond the nosepiece | 10 mm | 8 to 14 mm | none needed; note it |
| Head tube diameter | 4 mm | 3 to 5 mm | none needed; note it |
| Loop: nosepiece end to junction, each side | 54 cm | 48 to 60 cm | none needed for the task; a scripted demo's hand places change |
| Slide: moves when pushed with about 0.5 N, stays when let go | held by friction | | squeeze its sides as the maker says, or work it up and down a few times first |
| Head: across at the ears / front to back | 14.4 / 19.3 cm | 13.5 to 15.5 / 18 to 20.5 cm | choose another head |
| Nostrils: opening, depth | 9 x 14 mm, 10 mm deep | at least 8 x 8 mm, at least 8 mm deep | open them up with a drill or a round file, and say so |
| Ear: top of its root above the chin's underside | 7.2 cm | 6 to 8.5 cm | none needed for the task |
| Ear: gap between the pinna's rear edge and the head | 1.9 cm | at least 1.2 cm | choose another head (a tube has to lie behind the ear) |

**Mounting the head.** Screw or strap the head's base to the plywood, facing one edge, and clamp the plywood to the
table so that the head's axis is @HX@ cm from the line between the arm bases, on the centre line, and the head faces
the robot. Check with a ruler that the chin's underside is 12.5 cm above the table (pack under the plywood if not; the
simulated head stands on the table itself, so with 18 mm plywood use a head whose chin is 10.7 cm above its base, or
note the difference). **The board** is clamped across in front of the head, centred @BX@ cm out. **The cannula** is
laid on it as in the setup picture: nosepiece on a pencil line @NX@ cm out, prongs flat and pointing at the head,
tubes straight out over both ends of the board, the rest of the loop folded back to the junction with the slide next
to it. The supply tube is held by the spring clip, screwed to the board @CLIP@, with 14 cm of tube between the junction and
the clip; the rest of the tube is coiled on the table. The clip stands in for the connected supply tube being held: it
keeps the junction from being lifted when the slide is pushed up.

None of this has been built or tried on a real head.

## What the simulation simplifies

- **The tubes are chains.** Each head tube is 30 rigid links 18 mm long on joints that bend and twist against springs
  and do not stretch. The spring is an estimate for soft PVC tubing 4 mm across (bending stiffness 1.6e-4 N m2). Real
  tubing also keeps some of the curl of its packaging; here the shape the loop starts in is its relaxed shape.
- **Solver aids.** Each link is given 0.6 g of mass and each joint a little rotor inertia so that the chain stays
  stable; the extra weight is carried by an upward force on each link, so every part weighs what the real one does.
- **The slide is a rigid ring** with a slot the two tubes pass through, held where it is left by friction with the
  tubes. A real bolo grips until its sides are squeezed.
- **Rigid head.** Head, ears and nostrils are rigid convex pieces with one friction value; skin, cartilage and soft
  prongs give a little. The straight prongs stand in for curved ones.
- **Supply tube.** Only its first 21 cm are there, as 7 links, and the clip that holds it is a ball joint at a fixed point.
- **Estimated sizes**, as listed above.

## Nearest tasks

On the board, the nearest accepted tasks are "Put a resident's reading glasses on a care manikin: earpieces hooked
behind both ears, pads on the nose" (a rigid frame set on the nose and ears; nothing limp, nothing to cinch), "Fit a
filled oxygen bubble humidifier onto a flowmeter outlet: square on the thread, hand-tight, never cross-threaded" and
"Fit a yoke oxygen regulator onto a cylinder's pin-index valve: hold it on its hidden pins and tighten the T-handle"
(the oxygen source's end of the same therapy; rigid fittings), "Braid a practice mannequin head's long hair: three
sections, six crossings, outer over middle each time, that stay put" (limp strands on a head, crossed, not routed
round the ears and cinched), and "Hang a cable between two hooks with a set sag" (a limp cable laid over fixed
hooks). None of them puts tubing on a head or leaves a slide snug under a chin.

In the popular task sets (LIBERO, RoboCasa, SimplerEnv, BEHAVIOR-1K, DataCenterBench, RoboDojo) no task names a
cannula or oxygen tubing, as far as their task lists show.

## Sources

- American Thoracic Society, "Optimizing Home Oxygen Therapy. An Official American Thoracic Society Workshop Report",
  Annals of the American Thoracic Society, 2018 (abstract; quote above). https://pubmed.ncbi.nlm.nih.gov/30499721/
- Open RN, Nursing Skills, 11.6 "Checklist for Oxygen Therapy" (quote above).
  https://wtcs.pressbooks.pub/nursingskills/chapter/11-6-checklist-for-oxygen-therapy/
- AirLife, "Nasal Cannula, Hospital Use", user guide UG-20022-C1 Rev. 1 (the five steps quoted above).
  https://connect.myairlife.com/resources/UG-20022-C1%20Nasal%20Cannula%20Hospital%20User%20Guide%20Rev%201.pdf
- EMS Psychomotor Skills Lab Manual, "Nasal Cannula" (quote above).
  https://openoregon.pressbooks.pub/emslabmanual/chapter/nasal-cannula/
- Intersurgical, "Nasal cannulae" information sheet: "1165001 Adult, nasal cannula with curved prongs and tube 2.1 m";
  "Over-ear design Secure positioning"; "Non-slip toggle Enables user to adjust for best possible fit".
  https://au.intersurgical.com/content/files/61855/-800247416
- Walmart listing 1248561156 (the display head; lines quoted in the parts table; no price read). https://www.walmart.com/ip/1248561156
- Wikipedia, "Lumber", North American softwood sizes: a nominal 2 x 8 is 38 x 184 mm. https://en.wikipedia.org/wiki/Lumber

## Third-party assets

None. Every shape is built from primitive boxes, capsules and convex hulls in `cannkit.py`.
