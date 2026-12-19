# Reload a string trimmer's head with pre-cut line: ruled out offline (18 November 2026)

Idea: hold a free-spinning fixed-line trimmer head with one hand and push 204 mm pre-cut lines into its eyelets
until sprung cams grip them; worn stubs come out first through the central opening. Category would have been Impact
on jobs (Landscaping and Groundskeeping Workers, O*NET 37-3011.00, 1,188,600 employed in 2025).

Stopped at the offline gate by a fork builder. No simulator time, no Dream-1 credit, Brev not started. Written up
by the main session from the builder's report.

## Sources the builder fetched

- ECHO Rapid Loader instruction sheet (manualsdir.com/manuals/84996/echo-21560059-2.html, p. 2): "Insert pre-cut
  204 mm (8 in.) length of nylon cutting line", line 2.4 to 3.3 mm, and "Insert cutting line ends to center of head
  recess to insure easy removal of used lines." At least 153 mm stays outside each opening.
- Shakespeare Push-N-Load 2 Line sheet (a Home Depot PDF): "Simply push the line through until visible in the
  channel... Pull line to secure."
- US 6,928,741 B2 (patents.google.com/patent/US6928741B2/en), the only source for the mechanism: "spring biased
  toothed cams"; head "about 5 in"; spring "about 0.5 in-lbs" fully open; cam pivot to wall about 0.414 in.
- O*NET 37-3011.00: nearest statements are "Use hand tools, such as shovels, rakes, pruning saws, saws, hedge or
  brush trimmers, or axes." and "Maintain or repair tools, equipment, or structures...". Neither names string
  trimmers or line.
- Not found: any source saying this reload is routine landscaping work; any published head diameter, thickness,
  eyelet bore or central-opening size.

## Why it fails

| Check | Result |
|---|---|
| Holding the head | About 127 mm across; the gripper opens 93.9 mm. The only pinch is through the head's thickness with the fingers in its plane. Level head: reachable only at the near rim, with 0.08 to 0.12 rad of joint room and the arms 37 mm apart. Head tilted 35 degrees (builder's estimate of an upturned straight-shaft trimmer): no in-plane pinch reachable for the second line. Poses the solver accepts 30 to 50 degrees out of plane put the lower finger through the rim. |
| Push force | 1.5 to 3.0 N for .095 in line (from the patent's spring, with friction 0.15 to 0.35 assumed and the cam geometry read from a text summary). The fingertip stalls at about 3 N: no margin. |
| Worn stubs | A 16 mm fingertip would have to pinch a 2.4 mm line end inside the central opening around the mounting bolt. Judged from photos not to fit (estimate). |
| Picking up the line | Under 5 mm thick, so it cannot be pinched off the table; strips are sold loose in a bag, so any stand would be invented. |
| Line weight | .095 in line about 1.06 g (at the 1 g limit), .130 in about 1.99 g, with a density of 1.14 g/cm3 assumed, not fetched. |
| Rigid rod | Defensible: about 1 mm droop over 150 mm, buckling load about 18 N on 60 mm, modulus 2 GPa assumed. |

Estimates, not sourced: head 110 mm and grip depth 12 mm in `reach_head.py`, friction, density, modulus, the
35 degree tilt, the central-opening fit.

## Reviewer risks had it been built

- Accepted "Land a ferruled wire in the named push-in terminal" already pushes a thin wire into a sprung clamp and
  checks it with a pull; accepted "Feed filament into the feeder on top of a 3D printer" feeds a thin line into an
  inlet.
- A receipt-roll task was closed as "an occasional ... chore, not a core job task"; no source was found to answer
  that for trimmer line.
- Three things would have been staged: a head that is pressed rather than gripped, an empty head, a line holder.

## Lessons

- A reach pose with the hand out of a disc's plane is not a through-thickness pinch: check the finger geometry as
  well as the solver.
- Patents can give spring and cam numbers when makers publish none.
- Reading instruction-sheet PDFs whole costs a great deal of context.

Tool: `reach_head.py` (reach map for pinching the head's rim).
