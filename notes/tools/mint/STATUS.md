# Mint-box task: status and findings (19 Nov 2026)

**Built, not submitted.** Nothing committed, pushed or uploaded. `task.json` has no media field.

Task: `~/wt-mint/tasks/shake-two-mints-out-of-a-flip-top-box/` (branch of the same name).
Evidence: `~/benchmark-tasks/notes/submission/shake-two-mints-out-of-a-flip-top-box/` (`A`, `B`, `controls/*`, `dream`,
`dream200`). On the instance: task in `~/shake-two-mints-out-of-a-flip-top-box`, runs in `~/mint/`.

## Gate
1. Offline (dry_mint.py): IK error 0.09 mm, joint room at least 0.10 rad, arms at least 10 mm apart, on both layouts.
2. Flow: mints leave one or two at a time, only when the box is shaken or rocked. Held still at 80 degrees: one mint.
3. Lid: fingertip opens it (0.9 N at the lip) and presses it shut, every run since the grasp was fixed.

## What it took (in the order the problems appeared)
- **1 mm walls let a squeezing finger through.** Fix: a solid block of the box's outline that collides with everything
  except the mints (`UsdPhysics.FilteredPairsAPI` on the block, targets the mint bodies; authored at spawn, and the
  dangling targets resolve when the stage is parsed).
- **A 9 g box is not held by the contact solver between two fingers**: at any squeeze over about 5 N the fingers sank
  1 to 6 mm into it, the box shifted 2 to 7 mm, and a finger inside the box shot a mint off the table. Fix: body mass
  60 g with 51 g of weight carried by `permanent_wrench_composer` (re-applied every control step and after reset).
  After that the pads stop at 46.9 mm on the 47 mm box at any command.
- **A two-finger hold pivots about the pinch axis.** Fix: hold near the centre of mass (8 mm from the box's middle), pad
  patch 8 mm, pad friction 0.9.
- **Opening geometry decides the flow.** 10 mm across the thickness (2.5 mm ledges): singles and one pair, sparse.
  12 mm (1.5 mm ledges): pairs. Shaking through the thickness (`T8:0.2:6`) frees mints much faster than shaking along the
  length: it is what the `long` control uses.
- **The same strokes do different things in the two layouts** (A: two mints in the second burst; B: none in twelve
  bursts). The demo's strokes are found per layout by running a long plan, reading `left_at`, and cutting the plan after
  the second mint. A cut plan repeats exactly (A three runs, B two), also at 640 x 352.

## Tools here
`dry_mint.py` / `dry.sh` (offline dry run), `tipshape.py` (fingertip cross-sections), `mint-run.sh`, `mint-q.sh`,
`mint-dream.sh`, `mint-sync.sh`, `mintsum.py` (per-phase summary), `minttrace.py` (box against the left hand),
`mintsteps.py` (key steps of a run). `MINT_POUR="L55:1.0:0.6,S15:0.3:3,..."` overrides the strokes for a probe.

## Known weak points
- The demo is open loop and tuned per layout; it says so. A change to anything before the strokes changes which
  stroke frees a mint.
- Mints end against the dish's rim (3 to 4 mm inside it): they roll there after landing.
- Every size but the pack's outline and the mint's weight is an estimate; the pack's outline was read through a
  summary of a retailer's page, not word for word.
- The snap is a torque law applied at 20 Hz; the box's inertia is 60 g; the flap is 2 g.
- `mint-q.sh`'s check of the Dream test's log matched a number in a config line; the full run was started by hand.
