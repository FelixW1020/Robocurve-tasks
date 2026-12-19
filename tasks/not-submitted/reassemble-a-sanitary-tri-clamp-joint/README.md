# Reassemble a sanitary clamp joint after cleaning

One joint of a food line has been taken apart for cleaning. The machine side is a 1 1/2 in outlet ferrule that points
down, 22 cm above the table. The 90 degree elbow that goes under it hangs clean in a rack, the gasket lies on a peg,
and the clamp lies open on a stand. The instruction is only "The line has been cleaned. Put the joint back together."

## What the task asks of a robot

A sanitary clamp joint (often called a tri-clamp joint) is three loose parts and a clamp: two flanged ferrules, a
gasket with a raised bead that sits in a groove in each ferrule's face, and a hinged clamp whose V-shaped groove
closes over the sloping backs of the two flanges and draws them together. Every fit here is made by colliding shapes;
no rule places a part or shuts the clamp.

- **Three parts held in line by one hand.** The outlet points down, so nothing stays up by itself. The gasket is laid
  on the elbow's upper face, where its bead drops into the groove. The elbow is then lifted until the gasket's upper
  bead is in the outlet's groove, and held there. Let go before the clamp is on and the elbow falls (control run
  `nohold`).
- **A clamp half slid on over a made-up joint.** The clamp's groove is as wide as two flange rims and a gasket.
  While the left hand holds the elbow up, the right hand slides one half of the open clamp onto the two flanges from
  the side. With the elbow held 15 mm low (`low`), or with the gasket laid 8 mm off the middle so that it rides on its
  bead (`offgasket`), the groove does not go over both rims. Once that half is on, the left hand lets go of the bend
  (its palm stands only 11 mm below the clamp, in the way of the other half) and props the elbow up from underneath
  instead, its shut fingers under the rim of the elbow's lower flange, until the nut is tight.
- **The second half, the bolt and the lug.** The other half swings round the back on the hinge pin and has to
  thread its groove over the same two rims. It is swept round with the side of the fingers. Then the wing nut is
  taken end on by its wings, and the hand, staying in line with the bolt, draws the swing half shut with the bolt
  held out past the other half's lug, and swings the bolt into the lug's slot.
- **The wing nut.** It starts 1.25 turns back, which is what the bolt needs to swing past the lug. It is turned until
  it bears on the lug and a little more. A dealer's instruction for this clamp is "tighten the wing-nut until it
  becomes snug, then perform one more half twist". With the nut left as it was (`loose`), the joint hangs in the clamp
  but is not tight.

## Files

| File | What it is |
|---|---|
| `task.py` | The scene, the instruction and the scoring. |
| `clampkit.py` | The parts: the outlet, the elbow, the gasket, the clamp's two halves on their hinge, the swing bolt on its pivot, the wing nut on its thread. |
| `demo.py` | A scripted demo that reaches full score, and six control runs. |
| `test_scoring.py` | 37 checks of the shapes and fits, the thread, the layouts, the demo's plan and the scoring rule; no simulator needed. |
| `task.json` | The task's description for the board. |

## Running and scoring a trial

```bash
# a policy (Dream-1 here), 3,000 steps at 20 Hz; the score is printed at the end and written to the log
inspect-robots run --embodiment yam_arena --policy dream -E task=task.py -E object_jitter=0 -E control_hz=20 \
  -E cam_width=320 -E cam_height=176 --scorer task_score --max-steps 3000 \
  --instruction "The line has been cleaned. Put the joint back together."

python demo.py task.py out_dir --max-steps 3000      # the scripted demo: videos, setup.png, result.json
CLAMP_LOT=B python demo.py task.py out_dir --max-steps 3000   # the second layout
python demo.py task.py out_dir --mode nogasket       # a control run (nogasket, offgasket, low, nohold, loose, still)
python -m pytest -q test_scoring.py                  # the offline checks
```

- `object_jitter=0` is required: the clamp's four parts are placed to match each other exactly.
- There are no seeds. `CLAMP_LOT` picks the layout, A or B (see `task.json` for both). They differ in where the
  outlet, the rack, the peg and the stand are.
- A trial is at most 3,000 steps (150 s). It ends early once full score has held for 1 s.

- A simulated trial of 2,700 steps took 20 to 40 minutes on one L40S shared with other runs.

## Scoring

Scored at the end of the trial; the highest row that holds.

| Score | What has to hold |
|---|---|
| 0.25 | The joint is made up: the gasket lies on the outlet's face and the elbow's face on the gasket (each within 1 mm), both centred within 1.5 mm of the outlet's axis and square to it within 3 degrees. |
| 0.5 | Also the clamp is closed round both flanges: each half's ring within 2 mm of the joint's axis, its middle plane within 1.5 mm of the gasket's, square within 4 degrees, and the two halves within 4 degrees of shut. |
| 0.75 | Also the bolt lies in the slot of the other half's lug (within 5 degrees) with the wing nut beyond the lug. |
| 1.0 | Also the wing nut is tight (its face within 0.4 mm of the lug's and turned at least a quarter turn past the point where it first bore on it), both grippers are at least 3 cm from every part, and everything is at rest (in the last half second no part has moved more than 2 mm or turned more than 3 degrees). |
| 0 | Anything else. |

Why these numbers:

- **1.5 mm and 1 mm for the joint.** The bead is 3.2 mm wide at the face and stands 1.4 mm proud. A gasket more than
  1.6 mm off the axis is out of its groove, and one riding on its bead stands 1.4 mm off the face. Both limits are
  inside those.
- **1.5 mm for the clamp's height.** A clamp shut on the outlet's flange alone sits about 2.4 mm high, because the
  one flange is not in the middle of its groove.
- **A quarter turn.** The dealer's instruction is half a turn past snug. A quarter turn is asked for, so that a nut
  turned half a turn passes however the last bite of the hand ended.
- **Hands clear and at rest.** The elbow has to hang in the clamp by itself. A joint that is still being held scores
  0.75 at most.

On a real joint the rows can be judged with a rule and feeler gauges (the gap between the lugs, the gasket's edge
showing evenly all round between the rims), a mark on the wing nut for the turn, and a video for the hands and rest.

## Results

RESULTS_TO_FILL

## Related tasks on the board

The board (3,807 entries on 19 November 2026) has no sanitary clamp joint. The nearest accepted pipe joints, and how
this one differs:

| Task | What it tests | Difference |
|---|---|---|
| Make up a compression joint: pipe home, olive before nut, nut a turn past snug with a spanner | The order of the parts on the pipe, and a counted turn with a spanner. | There the parts stack on a pipe that holds them. Here nothing holds the parts: one hand keeps three of them in line under a down-facing outlet while the other closes a hinged clamp over them. |
| Push a coolant hose onto a barbed pump outlet and tighten its worm-drive clamp with a nut driver | A push fit, then a band clamp tightened with a tool. | The hose stays on the barb by itself and the band is already round it. Here the clamp is what holds the joint, and it has to be brought round both flanges from open. |
| Fit an inside-bolt-circle gasket into a spread pipe-flange joint and put all four bolts in | Sliding a gasket into a gap between two fixed flanges and dropping bolts through. | Both flanges are held by the pipework there. Here one side is loose in the hand, the gasket is located by its bead, and there are no bolts through the flanges. |
| Fit an O-ring onto a hydraulic plug | Stretching a ring into a groove without twisting it. | A seal fitted to one part. Here the seal has to stay centred between two parts while a third closes over them. |
| Couple a tractor's air line to the trailer's gladhand | Two seals face to face, a quarter turn to lock. | The coupling locks itself with one hand's turn. Here the lock is a separate hinged clamp with a swing bolt and a wing nut. |

The wing nut is turned 1.75 turns in the demo, of which 1.25 are what the bolt has to be backed off to swing past
the lug. The score does not rise for turning it further.

## Fidelity

Real, from makers' and dealers' sheets:

- The ferrule: 50.5 mm flange, 38.1 mm tube, 34.8 mm bore. The 1 in and 1 1/2 in sizes share this flange and one clamp.
- The gasket: 50.5 mm outside, 35 mm hole, 4.8 mm thick over its bead. The bead lies on a 43.6 mm circle.
- The elbow: 2.750 in centre to face, 2.250 in bend radius, 0.440 lb.
- The clamp: 44.4 mm across its inside, 53.6 mm across the bottom of its groove.
- "snug, then ... one more half twist" for the wing nut.

Estimates (no sheet found; see `clampkit.py`):

- The flange's edge thickness (2.85 mm) and the slope of its back (20 degrees).
- The gasket's flat thickness (2 mm), the bead's section (1.6 mm radius), its weight (5 g).
- The clamp's outside radius (34 mm), width (19 mm), hinge, lugs, bolt (3/8 in, 16 threads to the inch) and the long
  wing nut's shape; 0.4 mm of play each side between its groove and the two flanges. Its weight is 0.24 kg (0.53 lb); dealers' listings for this size give 0.41 lb to 0.64 lb.
- Friction (0.6 steel, 0.9 rubber), 0.03 N m of friction in the hinge pin and 0.012 N m in the bolt's pivot.

Simplified:

- Every part is rigid. A real gasket is squeezed about 0.3 mm; here the clamp closes onto a hard stop. "Tight" is
  therefore a count of turns past the point where the nut bears, not a torque. Makers rate the clamp at 25 in lb on
  the wing nut, which these grippers could not apply.
- The thread is a joint that draws the nut along the bolt by 1.59 mm for every turn, with at most 30 N. The nut
  cannot come off the bolt.
- Pin friction is a spring that holds the hinge or the bolt within 2 degrees of where it was last forced to, and
  slips beyond that.
- Round shapes are built from flat pieces: the ring from 8 pieces a half, the gasket and the faces' lands from 16.
- The rack, the peg and the stand are plain blocks. A plant would use a parts rack or a wash cart.
- The outlet hangs from a bar on a post. A real one is under a kettle, a hopper or a pump.

## Sources

Read for this task on 19 November 2026.

**Sizes and weights**

1. Hardware Factory Store, "Sanitary Clamps Spec Sheet: Sanitary Pipe Weld Ferrule + Tri Clamp + PTFE Gasket Set",
   https://cdn.shopify.com/s/files/1/0217/4736/8036/files/Sanitary_Pipe_Weld_Ferrule_and_Tri_Clamp.pdf (read in
   full, drawing and table). The 1 1/2 in row: clamp "ΦA 44.4", "ΦB 53.6"; gasket "ΦC 50.5", "ΦD 35", "E 4.8";
   ferrule "ΦF 34.8", "ΦG 38.1", "ΦH 50.5", "L 21.5"; "The above Dimensions are in millimeters."
2. Eldon James, "Sanitary Flange Sizing Guide",
   https://eldonjames.com/wp-content/uploads/2021/01/Sanitary-Flange_HOWTOSIZE_1118.pdf (read in full): "the 1\" and
   1.5\" tube end which share the 1.5\" Tri-clamp ferrule (1.984\" flange)".
3. Austenitex, "90 Degree Clamp Elbows", https://www.austenitex.com/90-degree-clamp-elbows (table read through a page
   reader): "B2CMP-G150 | 1 1/2\" | 2.750 | 2.250" under the columns Part Number, Tube OD, A, R.
4. MRO Supply, Dixon T2CMP-150PL 90 degree sanitary clamp elbow, https://www.mrosupply.com/products/841218/as-markdown/ (read
   through a page reader): weight "0.440 lb".
5. Sanitary Fittings, "Tri-Clamp Flanged Gaskets", https://sanitaryfittings.us/product/clamp-gaskets-flanged (table
   read through a page reader): the 1 1/2 in row "1.984 | 1.400 | 1.718 | 0.203" under columns A to D. The page does
   not say what the columns are. 1.718 in (43.6 mm) is taken here as the bead's circle; that reading is ours.
6. JME, "SS13MHM series single pin clamp", https://jmesales.com/jme-ss13mhm-series-single-pin-clamp (read through a
   page reader): "0.41 LBS" (one figure for the product, size not stated); inside diameter "2.122" for "1 to 1-1/2
   in."; "25 in. lb. of torque"; "Do not over tighten wing-nut as this may damage product."
7. Sanitary Fittings, "Sanitary Tri-Clamp Selection Guide", https://sanitaryfittings.us/?p=17336 (read through a page
   reader): one clamp, 13MHHM-1-304, for 1 in to 1 1/2 in tube; "A clamp should not be used to force together
   misaligned ferrules or compensate for a damaged gasket."

Seen only as search-result summaries, pages not opened (the sites refused the request): two dealers' listings of
0.5 lb and 0.63 to 0.64 lb for the 1 to 1 1/2 in single-pin clamp; a dealer's answer giving the bolt as 3/8 in-16; a
maker's note that a proper seal squeezes the gasket about 0.3 mm. The clamp's weight and thread here are estimates
consistent with those, and are marked as estimates above.

**How the joint is made and how tight**

8. Sanitary Fittings, "Tri-Clamp Single-Pin Heavy Duty Clamp (13MHHM)", https://sanitaryfittings.us/?p=1154 (read
   through a page reader): "A tri-clamp rubber gasket should be placed between the two flange ends to ensure proper
   fit and secure connection."; "tighten the wing-nut until it becomes snug, then perform one more half twist";
   "Pressure ratings assume wing nut tightened to 25 in/lb of torque."; its sizing table gives the 1 1/2 in ferrule
   as flange 1.984 in, tube 1.500 in outside and 1.370 in inside.
9. ProFlow Dynamics, "How to make a tri-clamp fitting connection",
   https://www.proflow-dynamics.com/how-to-make-a-tri-clamp-fitting-connection (read through a page reader): "The
   Clamp fits over the two ferrules and as it tightens it compresses the connection to seal on the gasket."

**Who does it**

10. International Association for Food Protection, clean-in-place slides,
    https://www.foodprotection.org/upl/downloads/library/cip-slides.pdf (read in full): "COP Clean out of Place •
    Pumps • Ball Valves • Angled tubing • Gaskets • Other parts that can't be CIP'd".
11. Precision Polymer Engineering, "How to measure and specify the correct Tri-Clamp sanitary gasket",
    https://www.prepol.com/downloads/tp00128-how-to-measure-and-specify-the-correct-tri-clamp-sanitary-gasket (read
    in full): "Sanitary fittings are an essential part of process pipework that is used in many food, beverage, and
    pharmaceutical plants."
12. O*NET OnLine summaries (read through a page reader), employment for 2025:
    - 51-9012.00 Separating, Filtering, Clarifying, Precipitating, and Still Machine Setters, Operators, and Tenders,
      https://www.onetonline.org/link/summary/51-9012.00: "61,400 employees"; "Assemble fittings, valves, bowls,
      plates, disks, impeller shafts, or other parts to prepare equipment for operation."; "Connect pipes between
      vats and processing equipment."
    - 51-9111.00 Packaging and Filling Machine Operators and Tenders,
      https://www.onetonline.org/link/summary/51-9111.00: "377,700 employees"; "Clean, oil, and make minor
      adjustments or repairs to machinery and equipment, such as opening valves or setting guides."
    - 51-3092.00 Food Batchmakers, https://www.onetonline.org/link/summary/51-3092.00: "176,800 employees"; "Clean
      and sterilize vats and factory processing areas."
    - 51-3093.00 Food Cooking Machine Operators and Tenders, https://www.onetonline.org/link/summary/51-3093.00:
      "31,200 employees"; "Clean, wash, and sterilize equipment and cooking area, using water hoses, cleaning or
      sterilizing solutions, or rinses."

    Only the first of these names assembling fittings. The other three name cleaning the equipment; that this
    includes remaking clamp joints on lines that have them is our reading, supported by source 10.
