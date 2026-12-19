# Drone compass task: status (written 00:00 UTC 20 Nov 2026)

**Built, not submitted.** Nothing committed, pushed or uploaded. `task.json` has no media field.

Task: `~/wt-drone/tasks/calibrate-a-drones-compass-by-turning-it/` (branch of the same name, untracked files:
dronekit.py, task.py, demo.py, test_scoring.py, task.json, README.md). Category: Other.
Evidence: `~/benchmark-tasks/notes/submission/calibrate-a-drones-compass-by-turning-it/` (`A`, `B`, `controls/*`,
`dream`, `dream200`, `pytest_sim.txt`). For an upload: model video `dream/dream_top_cam.mp4` (320 x 176), demo
`A/demo_top_cam.mp4` (640 x 352, 16 MB), screenshot `A/setup.png`.
On the instance: task in `~/calibrate-a-drones-compass-by-turning-it`, runs in `~/drone/`.

## Scores (all on the final code)

| Run | Score | Steps |
|---|---|---|
| Demo A | 1.0 | 2,077 of 3,000 |
| Demo B | 1.0 | 2,031 |
| Control still | 0.0 | 300 |
| Control short (level turn stopped at 21 of 36 sectors) | 0.0 | 2,003 |
| Control tilted (level turn at 30 degrees nose down; 16 sectors) | 0.0 | 2,301 |
| Control down (stood on the pad for the exchange; 21 then 22 sectors) | 0.0 | 2,261 |
| Control level_only | 0.25 | 1,038 |
| Control off_pad | 0.75 | 2,203 |
| Dream-1 200-step test | 0 | 200 |
| Dream-1 full run | 0.0 | 3,000 |

Tests: 55 pass on the Mac and in the simulator's Python.

## Gate

See `FINDINGS.md` (PASS). The plan is made by the demo script itself; `dry_drone.py` plays it offline with the arms'
real collision shapes and the task's own turn counter.

## What was learned

- Only a hand pointing straight down turns far about the vertical (230 degrees), and only below about 21 cm; tilted
  hands turn 50 degrees or less. A hand pointing straight down cannot back off upward from 20 cm: the other hand has
  to lower the object instead.
- A hand that is the sole holder must keep being commanded (with sag correction) while the other hand works: left
  alone, the left arm sagged 18 mm under the 249 g drone and the next grasp landed high.
- A waiting pose close to the arms' bases (x under 12 cm) solves in IK but is not reached in the simulator.
- Joint-space swings of an empty hand pass through the held object; straight-line moves with a turn on the way do
  not.
- The stock IK takes minutes for a few hundred poses; the demo carries its own solver with an analytic Jacobian.

## Weak points

- Importance: no source for a robot doing this; the case is the skill (three exchanges in the air, a full turn of
  a free object). Reviewers have closed tasks as "specialist".
- The fuselage section, where the arms leave it, motors, legs and propellers are estimates from photographs.
- The 20-degree limits and "either end down" are the task's choices; the manual gives no tolerance.
- Propellers are fixed with blades out sideways; the status light is not modelled.
- Each time the left hand closes on the tail it presses the drone down up to 18 mm for half a second.
- The tilted control is untidy: after the exchange the right hand could not reach its tilted poses (IK off by up
  to 136 mm) and the drone's tilt wandered between 2 and 27 degrees. It still scores 0.0 for the right reason.
- Dream-1's full run was started by hand: the queue's check for refusals matched the simulator's own configuration
  dump in the test's log and skipped it. One 200-step test and one full run were made, no more.
