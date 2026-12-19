# Put a child's bike helmet on a head form and fasten its chin buckle

A polystyrene mannequin head stands on a wood block, facing the robot. To the robot's left a child's bicycle helmet
rests on a low stand with its chin strap unbuckled; the ends of its two straps lie on the table. The instruction:

> Put the bike helmet on the head and fasten its chin buckle.

Category: Societal relatability. A helmet is put on a child and buckled before every ride. Safe Kids Worldwide's fit
check is what the score follows: "A helmet should sit on top of the head in a level position, and should not rock
forward, backward or side to side.", "The rim should be one to two finger-widths above the eyebrows.", "The helmet
straps must always be buckled, but not too tightly."

## What makes it hard

- **A bulky, light shell that only just fits.** The helmet is 21 cm wide, more than twice what a gripper opens to, so
  it is carried by its rim: one pad in a vent slot, the other under the rim. It has to come down over a head that its
  fit ring clears by 2 to 3 mm, and stay level when it is let go.
- **Limp straps.** Each chin strap is 15 cm of webbing ending in half a buckle. They trail off the table when the
  helmet is lifted, swing as it is carried, and hang wherever they come to rest beside the neck. The helmet has to
  come round by the front of the head so that one strap falls on each side.
- **Two hands in a small space.** The halves are taken from beside the neck, turned to lie flat under the chin, and
  brought together in line. The strap is too short to do this out in front of the face: it happens within about 3 cm
  of the chin and neck, with the two grippers' fingertips about 1 cm apart.
- **A real snap.** The plug's two prongs have to be pushed past the socket's mouth against their springs (about 5 N)
  and spring back out into its windows. Pushed in crooked, or not far enough, they do not latch.

## Files

| File | What it is |
|---|---|
| `task.py` | The scene, the instruction and the score. |
| `helmkit.py` | The parts: head on its block, stand, helmet, strap pieces, buckle halves and prongs, with their joints. |
| `demo.py` | A scripted open-loop demonstration and the control runs. |
| `test_scoring.py` | Offline checks of the scoring rule and the geometry (no simulator needed). |

## Running and scoring a trial

```bash
# a policy (Dream-1 here), RUNSTEPS steps at 20 Hz; the score is printed at the end and written to the log
inspect-robots run --embodiment yam_arena --policy dream -E task=task.py -E object_jitter=0 -E control_hz=20 \
  -E cam_width=320 -E cam_height=176 --scorer task_score --max-steps RUNSTEPS \
  --instruction "Put the bike helmet on the head and fasten its chin buckle."

# the scripted demo (about 6 minutes on an L40S, most of it start-up); writes videos and result.json
python demo.py task.py out/A --max-steps RUNSTEPS
HELM_LOT=B python demo.py task.py out/B --max-steps RUNSTEPS

# the offline checks
python -m pytest -q test_scoring.py
```

- `HELM_LOT=A` (default) or `B`: in B the head is 0.5 cm further away and 0.8 cm to the left, the stand 0.6 cm further
  away and 0.6 cm to the left.
- No random seed: nothing in the scene is random (`object_jitter=0`).
- A trial ends at full score held for 1 s, or at the run limit of RUNSTEPS steps (RUNSECS s).

## Scoring

Scored on the state at the end of the trial.

| Score | What has to be true |
|---|---|
| 0 | The helmet is not resting on the head, or a gripper still holds it. Also if anything listed under "Voids" happened. |
| 0.25 | The helmet rests on the head (its middle within 3 cm of the head's axis) and both grippers are 3 cm clear of it. |
| 0.5 | And it is level and faces forward: front rim 0.5 to 4 cm above the brow line, rim plane within 8 degrees of level, front within 15 degrees of the face's direction. |
| 0.75 | And the buckle is latched and hangs under the chin (its middle within 3 cm of the midline, 0 to 4.5 cm below the chin's underside, within 5 cm of the chin's point front to back), but a strap is twisted more than half a turn, or a gripper is within 3 cm of the helmet or buckle, or they are still moving. |
| 1.0 | All of that, neither strap twisted, both grippers 3 cm clear, helmet and buckle at rest (under 2 cm/s). |

Voids (the trial scores 0): the helmet or a buckle half ends off the table (5 cm below its top); the buckle is
fastened with the helmet on backwards (its front more than 90 degrees from the face's direction).

"Latched" in the simulator: the plug's body is home against the socket's mouth within 1.5 mm, the two are in line
within 8 degrees, and both prongs have sprung back out to within 0.5 mm of their rest places, which they can only do
with their barbs in the socket's windows.

## Scoring a real trial

With a ruler, a front photo, a side photo and the video:

1. Helmet on the head, grippers clear: by eye and the video.
2. Level and forward: measure from the pencil brow line up to the helmet's front rim (0.5 to 4 cm). Lay a ruler across
   the rim front to back in the side photo: its ends differ in height by no more than 3.4 cm (8 degrees over the
   helmet's 24.5 cm). In a photo from above, the helmet's centre line is within 15 degrees of the head's.
3. Buckle latched: pull the two straps apart by hand with a light tug (about 1 kg); the buckle does not open.
   Under the chin: ruler from the chin's underside to the buckle's middle (0 to 4.5 cm), and from the head's midline
   (3 cm either way).
4. Twist: follow each strap from the helmet to the buckle; the same face of the webbing is outward all the way, or it
   turns over less than once.
5. At rest: nothing moving in the last second of the video.

## The demo

DEMOTEXT

## Control runs

CONTROLS

## Dream-1

DREAM

## Getting the real parts

| Part | What to buy | Where the size here comes from | Price |
|---|---|---|---|
| Head | A white polystyrene mannequin (wig) head with a neck, about 28 cm tall and 53 to 54 cm round the brow | Retail listings give 53.5 cm and 28 cm for the common size; the listings could not be opened to quote, so the 28 cm and 53.4 cm used here are estimates. Measure the head bought and note the difference. | a few dollars (not verified) |
| Block and stand | One piece of nominal 4x4 softwood post, 8.9 by 8.9 cm, cut to 6.0 cm (block) and 13.5 cm (stand) | Nominal 4x4 lumber is 3.5 in (8.9 cm) square | under $15 (not verified) |
| Helmet | A child's in-mould bicycle helmet, size S (49 to 53 cm), with a dial fit ring, vent slots and a side-release chin buckle on 15 mm webbing; for example the Giro Scamp II youth helmet in S | The maker's and retailers' pages could not be opened to quote. The size range and the 225 g weight were seen only in search summaries, so every helmet number here is an estimate. | about $40 to $50 (not verified) |

Total: well under $100. Nothing is custom-made.

**Fixing the head.** Glue the head's neck to the 6.0 cm block's end grain, centred, with construction adhesive, and
push two 5 cm panel pins up through the block into the neck. Screw the block to the table with the head's axis at
x 28.0, y 0, facing the robot. Draw a pencil line round the head 18.5 cm above the block (the brow line).

**The stand.** Stand the 13.5 cm piece on end with its middle at x 24.0, y 24.0, its sides square to the table's, and
screw it down from below or with two angle brackets.

**The helmet.** Put it on the head by hand once. Turn the fit dial until the ring clears the head by 2 to 3 mm all
round (the helmet lifts off without dragging). Slide the side-strap dividers to sit just under where an ear would be,
6.6 cm below the rim, and set the chin strap so that each side has 15 cm of webbing between divider and buckle: fastened,
the buckle then hangs 1 to 2 cm below the chin. Tape or stitch the dividers so that they cannot slip.

**Checks before a session.** Helmet on the stand: rim 8 cm above the table, level, each strap laid out straight on the
table away from the stand. Helmet on the head, fastened by
hand: front rim 1 to 3 cm above the pencil line; buckle 1 to 2 cm below the chin. Buckle: it closes with a firm push
(about 0.5 kg on a kitchen scale) and opens when both prongs are squeezed.

## What the simulation simplifies

- **Helmet and head shapes are estimates.** The head is a stack of oval sections (no face); the helmet is a
  half-ellipsoid shell 2.5 cm thick, built from flat-sided pieces, with real slots where the vents are and a fit band
  just inside its rim. Vent places and sizes are my estimates of a typical child's helmet, not a measured product.
- **The side straps' Y is stiff.** On a real helmet the front and rear side straps meet in a sliding divider under the
  ear and are limp until the buckle is fastened. Here the Y down to the divider is a thin stiff tab that is part of
  the helmet, so each chin strap always starts from the same place.
- **The chin strap is ten jointed pieces a side.** Each joint bends freely and twists up to 15 degrees against a weak
  spring (0.002 N m/rad, an estimate) that stands in for webbing untwisting itself. Pieces of one strap do not collide
  with each other. A piece weighs 0.2 g and a buckle half 3 g; the solver is given heavier bodies and the extra weight
  is carried by a constant upward force, so they hang as light as the real ones. Air drag on the pieces is set high so
  that a swinging strap stops within about 2 s.
- **Strap length is fixed.** Tightening the strap through the buckle is not modelled; it is pre-adjusted, as on a
  child's own helmet.
- **The buckle is contact physics with estimated sizes.** Socket: a box with a mouth, a cavity and a window in each
  side wall. Plug: a body, a middle guide, and two prongs that each slide 1.9 mm across the plug against a spring of
  1,450 N/m and carry a barb with a ramp in front and a square back. That gives about 5 N to push the plug home (an
  estimate; no published figure for a helmet buckle's latching force was found). Squeezing the prongs to open it works
  too but is not part of the task.
- **The head and stand are fixed** (in the simulator they cannot move at all). In a real trial a head knocked off its
  block would end the trial.
- Not tried on a physical rig.

## Related tasks on the board

RELATED

## Sources

- Safe Kids Worldwide, "Bike Safety Tips", https://www.safekids.org/tip/bike-safety-tips (fetched 21 Nov 2026): "It is
  the single most effective safety device available to reduce head injury and death from bicycle crashes."; "A helmet
  should sit on top of the head in a level position, and should not rock forward, backward or side to side."; "The
  helmet straps must always be buckled, but not too tightly."; "The rim should be one to two finger-widths above the
  eyebrows."
- Bicycle Helmet Safety Institute, "How to Fit a Bicycle Helmet", https://www.helmets.org/fit.htm (fetched 21 Nov
  2026): "The helmet should sit level on the head, with the front just above the eyebrows, or if the rider uses
  glasses, just above the frame of the glasses."; "Then adjust the length of the chin strap so it is comfortably
  snug."
