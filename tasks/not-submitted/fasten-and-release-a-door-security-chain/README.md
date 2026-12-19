# Put a door chain on, open the door against it, then take it off and park it

A cut-down section of a door stands shut in its frame on the table, with a chain door guard fitted at its real
size: the slotted plate on the door, the chain holder on the frame post beside it, and the chain hanging from the
holder with its end stud parked in the holder. The door opens toward the robot and has a bar pull. The instruction
is "Put the door chain on, pull the door open as far as the chain lets it, push the door shut, then take the chain
off and park its end back in the holder."

## What the task asks of a robot

- **A small part that trails a chain.** The stud on the chain's end is held by a disc 9 mm across. It has to be
  taken out of the holder's keyhole, carried 10 cm along the door with the chain hanging from it, and kept pointing
  at the door while the chain pulls on it.
- **A headed stud through a keyhole, then along a slot.** The 7 mm head goes through an 8 mm keyhole in the face of
  a channel that stands 5.5 mm off the door, so the fingertips work within a centimetre of a vertical face. Once the
  head is behind the face the stud is slid 66 mm along a 4.2 mm slot to its closed end.
- **A door between the two halves of the job.** The door is pulled open by its bar until the chain stops it (here at
  about 28 degrees, with the latch edge 10 cm from the frame) and pushed shut again.
- **An order the hardware enforces.** The head only comes out at the keyhole end of the slot, and the chain reaches
  that end only while the door is shut or nearly so (open less than 16 degrees, 6 cm at its latch edge). So the door
  has to be pushed to before the chain can come off.
- **Putting it away.** The stud goes back through the holder's keyhole and down into its slot, where it stays when
  let go.

The scripted demo works the chain and the pull with its left arm and holds the door shut with its right while the
stud is taken out.

## Files

| File | What it is |
|---|---|
| `task.py` | The scene, the instruction and the scoring. |
| `chainkit.py` | The door on its hinge, the frame, the guard's plate and holder, the stud and the chain. |
| `demo.py` | A scripted demo that reaches full score, and the control runs. |
| `test_scoring.py` | 36 checks of the scoring rule, the milestones, the geometry, the shapes, both layouts and the text limits; no simulator needed. |
| `task.json` | The task's description for the board. |

## Running and scoring a trial

```bash
# a policy (Dream-1 here), 2,400 steps at 20 Hz; the score is printed at the end and written to the log
inspect-robots run --embodiment yam_arena --policy dream -E task=task.py -E object_jitter=0 -E control_hz=20 \
  -E cam_width=320 -E cam_height=176 --scorer task_score --max-steps 2400 \
  --instruction "Put the door chain on, pull the door open as far as the chain lets it, push the door shut, then take the chain off and park its end back in the holder."

python demo.py task.py out_dir                  # the scripted demo: videos, setup.png, result.json
CHAIN_LOT=B python demo.py task.py out_dir      # the second layout
python -m pytest -q test_scoring.py             # the offline checks
```

- `object_jitter=0` is required: the door, the stud and the chain's links are joined to one another where they start.
- There are no seeds. `CHAIN_LOT` picks the layout: A (the door's inside face on the plane x 36 cm, its latch edge at
  y -6.7 cm) or B (everything 1.5 cm nearer the robot and 2.5 cm further to its right).
- A trial is at most 2,400 steps (120 s). It ends early once full score has held for 1 s. The demo takes STEPS_A
  steps on layout A and STEPS_B on layout B; a simulated trial of that length took 10 to 20 minutes of wall time on a
  GPU shared with other jobs, part of it start-up.
- `result.json` from the demo holds the score, the task's own report at the start and end (the milestones and the
  step at which each was reached, the door's angle, where the stud is against the plate and against the holder),
  and a trace every 5 steps.

## Scoring

The score is the highest of four milestones, which have to come in this order.

| Score | What it takes |
|---|---|
| 0.25 | **Chain on.** While the door is shut (within 2 degrees), the stud's head is behind the plate's slot, at least 10 mm along it from the keyhole's centre. |
| 0.5 | **Door opened against it.** After that, the door is opened until its latch edge is at least 8 cm from where it is when shut, with the stud still in the plate. |
| 0.75 | **Chain off.** After that, the door is shut again (within 2 degrees) and the stud is out of the plate. |
| 1.0 | **Parked.** The trial also ends with the door shut (within 2 degrees), the stud's head behind the holder's keyhole, both grippers at least 3 cm from the stud and the bar pull, and nothing moving (the stud under 2 cm/s, the door under 0.2 rad/s). |
| 0 | The chain was never on with the door shut. |

- "Behind the slot" and "behind the keyhole" mean that the head's outer face is behind the sheet's inner face, with
  the stud's axis inside the opening.
- The latch edge's distance is the straight line between where its inside corner is and where it is when the door is
  shut (8 cm is 21 degrees on this 22 cm door). The chain stops the door at about 10.6 cm.
- Other ways to try it, and what they score: opening the door without the chain, 0; putting the chain on an open
  door, 0 until the door is shut with it on; putting the chain on and never opening the door, 0.25 however it ends;
  leaving the door open at the end, at most 0.5; taking the chain off and letting it hang, 0.75.

## Scoring a real trial

From the video, and one photograph at the end:

- Chain on: the disc sits against the channel's face at least 10 mm from the keyhole's centre (a rule laid along the
  plate), and the door is shut.
- Opened against it: with the stud still in the slot, the gap at the latch edge reaches 8 cm (a tape measure, or a
  mark on the table 8 cm from the edge's shut position).
- Chain off: the door is shut and the stud is no longer in the plate.
- At the end: the door shut (the latch edge within 8 mm of its shut position, which is 2 degrees), the stud hanging
  in the holder's keyhole, both grippers at least 3 cm from the stud and the bar, nothing moving in the last second.

The task has not been run on a physical rig.

## The demo

`demo.py` uses no vision and never reads the state of the door, the stud or the chain. Every target comes from the
layout constants in `task.py` and the sizes in `chainkit.py`; the only feedback is each hand's own measured position
and direction (the robot's proprioception). That is used in two ways: to correct for the arm's sag, and, in the
second half, to feel for the hardware's edges. The left arm works the chain and the door's pull; the right arm only
holds the door shut while the stud is taken out.

1. **Take the stud from the holder.** The left hand comes in front of the door, level, its fingers pointing at the
   door and closing along its face. It closes on the disc with the lower edges of its fingertips, so that the chain
   hangs clear below them, lifts the stud out of the holder's slot to the hole, waits until it is on the hole's
   centre, and draws it 7 mm out. Held, the stud points about 11 degrees up, as it hangs, so its head rides 1.2 mm
   above its disc: the demo aims the head, not the disc.
2. **Put the chain on.** It carries the stud 10.3 cm along the door to the keyhole, waits on its centre, puts the
   head through, rises 1.2 mm to the slot's line, slides the stud to the slot's closed end, opens and draws back.
3. **Open the door against the chain, and shut it.** The same hand turns to point 40 degrees down, closes on the bar
   pull and swings the door open (it is told 26 degrees and reaches about 22, DOOR_MM mm at the latch edge; the
   chain goes taut near 28); waits a second; pushes the door shut, a degree past shut; lets go.
4. **Take the chain off, finding the keyhole by feel.** The right hand lays its closed fingertips on the door's face
   near its latch edge and presses lightly (about 2 N): the door section has no latch, and without this a pull on
   the stud opens the door. The left hand takes the stud again at the slot's closed end, a little deeper in its
   fingertips than before, and from here it steers by where it reckons the stud is from its own measured pose. It
   slides the stud back toward the keyhole, bearing down lightly; creeps down until the stud stops (the neck is on
   the keyhole's lower edge); creeps back toward the slot until it stops again (the neck is against the end of the
   slot's lower edge); comes away from that stop by 2.25 mm, half the difference between the keyhole and the neck,
   and up by 2.25 mm less the head's 1.2 mm rise. The head is then in the middle of the keyhole and it draws the
   stud straight out. If the stud does not come (it has not moved 1.8 mm outward), it pushes back in, steps aside on
   a ring of 0.6, 1.2 and 1.8 mm, and pulls again, up to 24 times. FELT_OUT
5. **Park it.** The right hand lets go of the door. The left hand carries the stud back to the holder and creeps
   toward the hole. If the head touches the holder's face (the hand stops before it is in), it backs off, steps
   aside on the same ring and tries again. FELT_PARK Once the head is through it lowers the stud into the slot,
   with a little side-to-side so that the neck finds it, lets go, and both hands go back to their ready poses.

While the stud sits in the holder, the keyhole or the slot, the hand's sag correction is held still along the
directions in which the stud cannot move (otherwise it winds up against the hardware and the hand jumps when the
stud comes free); while the hand waits on an opening the correction is slowed so that it does not hunt; and after
creeping against a stop the hand is told back to where it is before it moves on, so that it stops pressing.

STEPS_TABLE

## Control runs

All on layout A.

CONTROL_TABLE

## Dream-1

One run, 2,400 steps, layout A (after a 200-step test, which also scored 0): **0.0**. In the first few seconds
both arms reached forward and closed their grippers, and they held them just above the top of the door's frame,
one over each post, shifting a little, for the rest of the 120 seconds. Neither hand took the stud or the bar pull;
in the video the stud stays parked in its holder and the door stays shut.

## Building it for real

- An Ives 481 chain door guard (plate 3-3/8 x 1-7/16 in, holder 1-10/16 x 3/4 in, chain 4-3/4 in), or another
  slide-plate chain guard of that size.
- A piece of 35 mm door blank or board, 22 x 20 cm, hung on one butt hinge between two posts on a base board, with
  3 mm under it and 3 mm at its latch edge; a stop behind it so that it shuts flush with the posts' faces. Clamp the
  base to the table.
- The plate on the door, level, its centre line 10 cm above the table and its frame-side end 8 mm from the latch
  edge; the holder upright on the latch-side post, its middle 10 cm above the table and its door-side edge 6 mm
  from the post's edge.
- A bar pull (or a knob) on the door 14 cm from the latch edge.
- Tape marks on the table for the frame in the two layouts, and one 8 cm from the latch edge's shut position.

Resetting: shut the door, park the stud in the holder, let the chain hang.

## What the simulation simplifies

- Everything is rigid.
- **Sourced** (the maker's brochure): "Door Plate: 3-3/8" Long x 1-7/16" Wide" (85.7 x 36.5 mm); "Chain Holder:
  1-10/16" High x 3/4" Wide" (41.3 x 19 mm); "Chain Length: 4-3/4"" (120.7 mm); a "welded twist link steel chain";
  and that the holder keeps the chain "in stationary position when door guard is not in use".
- **Estimates, not measurements,** taken from the brochure's photograph scaled by the plate's length (no maker
  publishes a drawing with them, and none was measured): the slot's width (4.2 mm) and length; the keyhole (8 mm);
  the channel (13 mm wide, 5.5 mm off the door); the sheet (1.5 mm); the stud (head 7 x 2 mm, neck 3.5 x 3 mm, disc
  9 x 4 mm); nine links; where on the holder the chain's eye and the park hole are; the masses (stud 4 g, a link
  1.2 g); friction (0.3 metal on metal, 0.9 against a gripper's rubber pad).
- **The holder's park opening is modelled as a keyhole:** an 8 mm hole with a 4.2 x 5 mm slot running down from it.
  The photograph shows a hole and cannot show whether it has a slot. In the simulator a plain hole wider than the
  head did not keep the stud in: it tipped out under the chain's weight. A real holder may keep it another way.
- Keyholes and the stud's seat in them are square in the collision model (8 mm across); the stud's head and disc are
  twelve-sided.
- **The chain** is nine round-ended bars, 13.4 mm from joint to joint, on ball joints: it hangs, drapes and goes taut
  like a chain, but its links are not interlocked rings and they do not collide with one another (its two legs hang
  against each other when it is parked).
- The stud and the links are given more inertia than their mass (60 g and 12 g bodies) so that the contact solver
  holds them, and a constant upward force carries the difference: each weighs what the real part would.
- **The door is a cut-down section,** 22 cm wide and 20 cm tall at a real door's 35 mm thickness, 0.77 kg, with the
  guard about 10 cm above the table. Nothing in the task depends on a full door's weight, and the guard is not
  loaded: the door is opened against the chain with the arm's own gentle pull. The door has no latch; its hinge has
  a little damping (0.05 N m s/rad, an estimate). The bar pull stands in for a door's knob.
- The plate's and the holder's screws are not modelled.

## Related tasks on the board

No accepted or pending task has a door chain or any headed stud put through a keyhole and run along a slot (the
accepted tasks in this repository, and the board's titles as of 19 November 2026).

- "Secure a free-standing gas cylinder to its wall bracket with the bracket's chain" (accepted) is the nearest: a
  chain's free end is taken to a catch and the result is pulled on. There the chain is drawn round a cylinder and
  one of its links is dropped over an open J-hook, and the pull is applied by the scorer. Here the chain ends in a
  stud that goes through a keyhole and along a closed slot on a vertical face, the robot itself opens the door
  against it, and the job is then undone in the order the hardware enforces.
- "Lock a bayonet cap into its socket" (accepted) is also an entry followed by a guided move, but of a hand-sized
  cap turned in a fixed socket, with nothing trailing from it.
- "Add your padlock to a group lockout hasp" and "U-lock a bike wheel to a stand with an angled bent-foot
  engagement" (accepted) put a shackle through an opening; neither slides a captive part along a track.
- Two pending tasks, one closing a wall-mounted belt barrier and one returning a shopping trolley with its chain
  key, each take an end fitting to a receiver; neither has a keyhole slot or a door.

## Sources

- The maker's brochure for its door guards (Ives, "Door Guards", page D7:
  s3.amazonaws.com/s3-absupply-net/pdf/ives/ives-doorguards-brochure-103.pdf), read directly (text extracted from
  the PDF): "481 Chain Door Guard"; "Permits the door to be slightly opened to allow viewing."; "Narrow chain holder
  maintains chain in stationary position when door guard is not in use, eliminating marring of door and frame caused
  by dangling chain."; "Welded twist link steel chain finished to match door plate and chain holder."; "Door Plate:
  3-3/8" Long x 1-7/16" Wide"; "Chain Holder: 1-10/16" High x 3/4" Wide"; "Chain Length: 4-3/4"". The estimates
  above were scaled from the photograph on that page.
- A retailer's listing of the same guard (americanlocksets.com/ives-481-chain-door-guard), through an automatic
  summary of the page: the same three dimensions.
- Another maker's data sheet (ERA, "Standard Door Chains and Viewers", read directly as page images) has a drawing
  of a slide door chain with outside sizes only (plate 86 x 41 mm, 8 mm high, chain 200 mm) and shows a keyhole in
  its smaller plate. It was used only as a check that the estimates are of the right order, and for the idea that a
  chain's stud is kept in a keyhole.
- None of these gives the slot's width, the keyhole's size or the stud's sizes.
