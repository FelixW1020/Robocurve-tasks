# Table fan task: status at 03:40 UTC 19 Nov

**Built, not submitted.** Nothing committed, pushed or uploaded. `task.json` has no media field.

## Evidence (all on the final code)
- Demo 1.0 on layout A and layout B: full score at step 2,335, trial ends at step 2,354 of 3,000.
- Controls on A: still 0.0; blade put on 30 degrees off the pin 0.25 (cap never caught; the hub later dropped); no
  fingertip stop 0.25 (cap not tight); clips left open 0.5 (grille flat and under the lip but 5.0 mm off centre).
- Dream-1: 200-step test 0.0, full 3,000-step run 0.0.
- 32 offline tests pass on the Mac and in the simulator's Python.

## Where things are
- Code, README, task.json: `~/wt-fan/tasks/put-a-table-fan-back-together/`.
- Media and results: `~/benchmark-tasks/notes/submission/put-a-table-fan-back-together/` (`A`, `B`, `controls/*`,
  `dream/video`, `dream/test200`). For an upload: model video `dream/video/~f1~scene-0-e0~top_cam.mp4`, demo
  `A/demo_top_cam.mp4`, screenshot `A/setup.png` (640 x 352).
- On the instance: task in `~/put-a-table-fan-back-together`, runs in `~/fan/` (`A`, `B`, `c_*`, `dream`, `dream200`).
- Tools here: `dry_fan.py` (offline dry run), `fan-run.sh`, `fan-q.sh`, `fan-dream.sh`, `fansum.py`, `fan-sheet.py`,
  `dream-sheet.py`, `fan-sync.sh`, `via_clip.py`.

## Known weak points
- The demo lays the grille 3 to 5 mm off centre; the clips centre it. So no control shows 0.75 on its own.
- Margins at the grille are 2 to 3 mm (between the blades' tips and the support's lip).
- Every size is an estimate; the thread is a joint with a 4 mm pitch; clip positions are assumed.
- The freed shaft can creep (0.3 to 2 degrees a second).
- Rest is judged from positions over half a second, because reported speeds of the sprung clips chatter.
- Layout B's pin angle was changed from -20 to +15 degrees: at -20 the right hand could not back off the blade.
