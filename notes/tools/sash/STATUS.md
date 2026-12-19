# Window sash task (tilt-window-sash-back-in): status at 06:05 UTC 19 Nov 2026

**Built, not submitted.** Nothing committed, pushed or uploaded. Six files are modified in
`~/wt-sash/tasks/tilt-window-sash-back-in/` (branch `tilt-window-sash-rev3`, on top of fe0bb59).
`task.json` still carries the old media ID (M-WWFJ4G): a new upload has to replace it.

## What the task is now
Real makers tell owners to push a tilted sash home until both latches click; nobody holds the latches in on the way
back (only Stanek's tilt-in *sliding* window says to). So the task is: raise the sash and push it home until both
latches click. The 3 cm buttons are gone. Each latch is a low housing (80.2 x 33.3 x 4 mm), a finger tab 8 mm above the
rail and a bolt with a 45-degree wedge nose standing 11 mm out. Nothing is gripped: each open gripper holds one end of
the top rail like a fork (lower finger under the edge), the two raise the sash, then the fingertips push it home.
Category: Societal relatability.

The 1.0 tier also needs both grippers at least 3 cm from every part of the sash for the whole 1 s hold (points along
both fingers and the palm, as in the fan task); until then 0.75. The demo's last move takes the hands down and back:
3 cm clear from step 335, 15 cm away at the end.

## Evidence (all on the final code; file checksums on the instance match the Mac)
| Run | Score | Steps |
|---|---|---|
| Demo, layout A | 1.0 | 0.25 at 185, 0.5 at 250, 0.75 at 280, grippers clear 335, 1.0 at 355, ends 371 |
| Demo, layout B (1 cm nearer, 2 cm left) | 1.0 | the same steps |
| Control: still | 0.0 | 120 |
| Control: gentle (raised to the liners, no push) | 0.5 | stops at 10.56 degrees, latches 0.0 mm, 588 steps |
| Control: one hand does everything | 0.0 | sash never leaves the block, 480 steps |
| Control: two-hand lift, one-hand push | 1.0 | 1.0 at 355 |
| Dream-1, 200-step test | 0.0 | 200 |
| Dream-1, full run | 0.0 | 1,200 (arms reach toward the jambs; the sash stays flat). Not rerun after the grippers-clear rule: the scene is unchanged and the sash never left the block |

Springs at 100, 300 and 700 N/m in place of 400 also brought the sash upright and latched (runs made before the
grippers-clear rule; not rerun).
Tests: 22 pass on the Mac and 22 in the simulator's Python, for each layout.

## Where things are
- Media and results: `~/benchmark-tasks/notes/submission/tilt-window-sash-back-in/rev3/` (`A`, `B`, `controls/*`,
  `dream/video`, `dream/test200`, `pytest-sim.txt`, `md5-sim.txt`). For an upload: model video
  `dream/video/~f1~scene-0-e0~top_cam.mp4`, demo `A/demo_top_cam.mp4`, screenshot `A/setup.png` (640 x 352).
- On the instance: task in `~/sash-task`, runs in `~/sash/` (`final/*`, `dream`, `dream200`, earlier diagnostics).
- Tools here: `gate1.py`, `branch.py`, `way.py` (reach), `dry_sash.py` (offline dry run), `probe_geom.py` (prints the
  real collider corners), `sash-sync.sh`, `sash-run.sh`, `sash-q.sh`, `sash-dream.sh`, `sash-wait.sh`, `sources/*.pdf`.

## Sources
Checked word for word against the downloaded PDFs in `sources/`:
- Gentek, https://gentek.ca/wp-content/uploads/sites/2/2021/01/Window-CareMaintenance-English.pdf : "To replace the
  sashes to the operating positions, hold the top rail of the sash with both hands and push it all the way into the
  main frame tracks. Make certain that the tilt latch buttons click in to lock the sash in the main frame. If the tilt
  latches are not reengaged in the main frame, the sash may fall inward unexpectedly."
- Vinylmax, https://www.vinylmax.com/wp-content/uploads/2019/06/Vinylmax-Care-and-Maintenance-Guide.pdf : "Tilt-Latch
  -these latches are spring loaded and when engaged, allow your window sash to be released from the frame." "To return
  the window sashes to their normal location, one at a time hold the top rail of each sash and firmly push it all the
  way back into the frame. Make sure that both tilt-latches click back into the frame"
- Champion, https://www.championwindow.com/service/double-hung-sash-removal-replacement : "Raise the top of the sash
  back towards the window frame, and push it into place until you hear the tilt-latches click."

Read through the page-fetch tool (its summary, not raw HTML); fetch again before submitting:
- All About Doors, SKU 503060-KIT,
  https://www.allaboutdoors.com/Spring-Loaded-Vinyl-Tilt-in-Finger-Latch-Pairs-Choose-Color_2 : "Spring Loaded vinyl
  tilt in finger latch." "Used on Aluminum and Vinyl Single or Double hung windows." "Screws to top of sash." "Screw
  Hole Spacing: 2-1/8 in." "Length: 3-5/32 in." "Width: 1-5/16 in." "Latch Extension: 7/16 in."
- Kinro 14 x 27 in window, item KVS1427V, https://mobilehomepartsstore.com/parts/KVS1427V.html : rough opening
  14.25 x 27.25 in, "Tilting Bottom Sash" "Yes", "Yes, they slide up and down, but they also tilt for easy cleaning.",
  $165.99, "IN STOCK & Ships 2-3 Business Days". Its latches were not examined and it is narrower than the model.

Could not be fetched: Home Depot, Lowe's, eBay, Zoro, SWISCO, Milgard, Ply Gem, Alside (encrypted PDF).

## Estimates (all marked in the README)
Housing height 4 mm; tab 22 x 12 mm, 8 mm high; nose 12 mm thick with a 45-degree ramp; spring 400 N/m; latch
friction 0.2; vinyl friction 0.4; latch moving part 20 g; sash 1.8 kg; jamb slot 14 x 12 mm; liner 3 mm clear.
The 11 N push is calculated from these, not measured.

## Risks
- Reviewers have listed "lifting a hinged part until its spring latch catches" as already covered. This is the largest.
- The latch tabs are never touched, so the fine handling the first version claimed is gone.
- Two hands are shown to be needed only by one script (one hand alone 0.0); a one-hand pinch of the rail was not tried.
  The one-hand push scores 1.0.
- No run shows 0.75 as a final score (it needs the sash let go between 3 and 1.5 degrees).
- The real part's nose shape and spring force are not published; the stock window differs in size.

## Lessons
- A 2 mm box turned 45 degrees worked as a dead stop in PhysX; a solid convex wedge worked first time.
- Logging commanded-minus-actual hand position and latch travel told a hard stop from a weak push in two runs.
- Removing the suspect part entirely (bolts off: 1.0) isolated the fault faster than tuning.
