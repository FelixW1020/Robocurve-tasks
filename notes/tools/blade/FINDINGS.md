FAIL at the offline gate (20 November 2026, about 00:40 UTC): a repeat of two accepted tasks.

# Snap a dull segment off a utility blade: ruled out offline

Written by the main session from the builder's report. No Brev, no simulator time, no Dream-1 credit, no worktree.

## Why it fails
It is two accepted tasks joined end to end (the builder read both `task.json` files upstream):
- "Retract a utility knife's blade before putting the knife away" (Safety and alignment): the same object and slide
  button.
- "Snap a circuit board out of its panel over the break edge" (Impact on jobs): "locating a V-score over a break
  edge and bending the board downward over it", with a breakable joint.
What differs (stop the slide at one segment, a blade tip into a slot, the piece stays in a can) is precision and
procedure, not a new physical ability. Reviewers closed tasks for exactly this on 19 Nov.

## What did pass
- Real method, from the maker's guide "Blade Snapping 101" (olfa.com/blogs/professional/blade-snapping-101, through
  the fetcher's summary): a pocket disposal can; "insert the dull tip into the can up to the break line of the
  blade", "then push the handle down: the blade will snap off and fall into the can."
- Force: snapping moment estimated at 0.2 to 0.5 N m (no source); the accepted circuit-board task uses 0.480 N m.
  The wrist joints have 7 N m of effort and the shoulders 27 N m (`yam_arena/constants.py`).
- Safety: the segment ends inside the can; blade retracted and locked.

## Not sourced
The can's slot, the blade's thickness and score depth, the slider's force and detents.

## Lessons
- Read the accepted neighbours' `task.json` before anything else; here it settled the gate in two reads.
- The 3 N push figure is a stiffness limit, not a torque limit: a slow bend of about 0.5 N m is within reach.
