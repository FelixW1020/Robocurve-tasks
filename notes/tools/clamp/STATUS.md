# STOPPED on Felix's word, 21:20 UTC 19 Nov 2026 (written by the main session)

**Dropped, not finished.** Nothing committed, pushed or uploaded. The worktree `~/wt-clamp` is left as it was (all
work uncommitted). Simulator logs of every run: `sim-logs.tgz` in this folder.

Where it stopped, after about four hours and six rounds of full runs:
- Works on both layouts: gasket onto the elbow, elbow raised to the fixed ferrule, the clamp's held half pushed on
  (the scorer's "made", 0.25, from about step 700).
- Never worked: the swing half swept round ("round"), the bolt into its slot ("caught"), the wing nut ("tight").
  In round 4 (A4, B4) the made joint was knocked apart at steps 1,080 to 1,120, where the sweep begins; in round 6
  B6 lost it at step 1,080 again and A6 still held at step 1,040 when the runs were stopped.
- Not run: controls, Dream-1.

Why it was dropped (the main session's judgement, agreed by Felix): the last step is tightening a wing nut while the
other hand holds the part, which reviewers were calling an already-covered ability on 19 Nov ("holding one part while
turning another"); the jobs category was drawing "not core work of 500,000" closures; and three of four steps were
unproven with three days left.

---
(The builder's own note from 20:00 UTC follows.)

# Sanitary clamp joint task: status at 21:12 UTC 19 Nov 2026

**Not finished: the demo has not reached 1.0.** Nothing committed, pushed or uploaded. `task.json` has no media
field and its `scores` field is not filled in. Dream-1 was not run (it comes only after a full-score demo). No
control run was made.

## Where things are
- Code, README, task.json: `~/wt-clamp/tasks/reassemble-a-sanitary-tri-clamp-joint/` (branch of the same name).
  `clampkit.py` and `demo.py` are BUILT by `build.py` / `build_demo.py` from pieces in the session's scratch folder
  (`/private/tmp/claude-501/-Users-felixwang1020/60228438-ada4-4858-abdf-a8c59bb2f796/scratchpad/clamp/build/`), a
  copy of which is in `build/` here. If you edit the built files directly, stop using the build scripts.
- Tools (this folder): `dry.py` (offline dry run of the whole arm plan: reach, arm-to-arm clearance), `clamp-sync.sh`,
  `clamp-run.sh`, `clamp-q.sh`, `clamp-wait.sh`, `clamp-hold.sh`, `clampsum.py` (trace summary), `grip.py` (where a
  part sits in a hand), `clamp-dream.sh` (not yet used), `g*.py` (reach studies), `FINDINGS.md` (the offline gate).
- On the instance: task in `~/reassemble-a-sanitary-tri-clamp-joint`, runs in `~/clamp/`. The instance was already
  running when the simulator work began; it was not started, stopped or deleted from here.
- 37 offline tests pass on the Mac; 36 passed in the simulator's Python (before the pin-friction test was added).

## What works in the simulator
- Gasket: off its peg by the rim, onto the elbow in its rack (0.3 to 0.5 mm off centre, flat). Both layouts.
- Elbow: taken by its bend (hand rolled along the tube), carried level, raised to the outlet. With the clamp's half
  pushed on, the joint scores "made up" (0.25) on both layouts.
- Clamp: taken off its stand, carried level, its held half pushed onto the two flanges (1 mm off the axis).
- The swing half's sweep round the back works (125 to 58 degrees open).
- The hinge and the bolt's pivot now hold still (a hold-then-slip spring; a damping-only drive did not hold them).

## What does not work yet
- **The hand-over.** The left hand's palm stands 11 mm under the clamp, in the swing half's way, so it lets go of the
  bend after the first half is on and props the elbow from underneath instead. While it moves, the elbow hangs in the
  half-on clamp. That held in six runs and fell in one (layout A, run `A4`: clamp and elbow dropped to the table).
  Next thing to try: keep the right hand's grip on the held half until the left hand's prop is in place.
- **The wing nut.** The end-on hold on the wings, the pull that shuts the swing half, the bolt into the slot and the
  turns have not yet run with the parts where the plan expects them (every earlier attempt was upset by the creeping
  pins or the left hand). `SWEPT = 59` (degrees left open by the sweep) is measured from two runs.
- Controls, Dream-1, final README numbers, `scores`.

## Estimates and sources
See the README's "Fidelity" and "Sources". Weights of the clamp from two dealers (0.5 lb, 0.63 to 0.64 lb), the
3/8-16 thread and the 0.3 mm gasket squeeze were seen only as search summaries (the pages refused the request).
Category: "Impact on jobs" is only partly supported: O*NET names assembling fittings for 51-9012.00 (61,400
employed) only; for 51-9111.00 (377,700) and 51-3092.00 (176,800) it names cleaning the equipment.

## Lessons
- Jointed parts that run through each other (bolt in lug, nut on bolt) must be collision-filtered from spawn
  (`UsdPhysics.FilteredPairsAPI`), or they push each other apart before the joints are made.
- A damping-only angular drive (stiffness 0, target velocity 0, a force limit) gave no pin friction here: hinged
  parts crept 0.6 to 2 degrees a second on a 5 degree tilt whatever the damping or limit. A position drive whose
  target is dragged along once the pin is forced past a slip angle holds them (`pin_step`).
- A loaded hand tilts 2 to 5 degrees as well as sagging 12 to 14 mm (200 g at a level hand). Correct the tilt from
  the gripper's measured rotation (`Sag.twist`), and let the correction run while a hand lets go, or the arm springs
  up 12 mm when the load leaves it.
- The fingers are wedges (22 mm wide at the tip, 68 mm at the root; 11 mm thick at the tip, 48 mm at the root) and
  the palm bar is 102 x 65 mm, 70 to 90 mm behind the tool point. A level hand's palm reaches 58 mm above and below
  its tool point, so a level hand holding something 70 mm below a work plane leaves 11 mm.
- A level right hand reaches the whole work area pointing anywhere from straight ahead to straight left, rolled 0 to
  180 degrees. It cannot point right of straight ahead (-5 degrees is the limit), toward the robot, or up; a level
  left hand cannot point up either. A hand-down pose is out of reach above 16 cm beyond 35 cm from the arm's base.
- Pads on a bend: grip where the hand can be rolled to lie along the tube, clear of the flange (the wedge fingers hit
  the flange otherwise), and expect the part to settle about 3 mm in the closing pads.
- A step in the simulator took 0.4 to 0.9 s with other runs on the GPU (a 2,700 step demo: 20 to 40 minutes).
