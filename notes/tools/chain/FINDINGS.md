STOPPED for good, 05:32 UTC 20 November 2026: no single demo scores 1.0 on both layouts.

# Door security chain: findings

Written by the main session from the builder's messages and reports. Nothing committed, pushed or uploaded.
`~/wt-chain/tasks/fasten-and-release-a-door-security-chain/` holds the kit, task, tests, a README with three
placeholders, a task.json whose scores say PENDING, and `demo.py` in its last (worse) version. Logs: `sim-logs.tgz`
here. Results: `notes/submission/fasten-and-release-a-door-security-chain/runs/`.

## Best results, on different codes
- Layout A 1.0: the first demo (run `f1`; its script was overwritten). The builder called it lucky.
- Layout B 1.0: run `b11` (one level hand, stud pinched at the fingertips' lower edges).
- Every run of the later demo, both layouts: chain on (0.25) and door opened 8.5 cm against it (0.5).
- Dream-1 full run 0.0 (kit and task.py unchanged since).

## What fails
Taking the stud back out of the plate. Its height in the fingers after the second grasp differs between layouts by
about 2 mm, against a 0.5 mm clearance; on B the stud stays put while the hand moves (cause not found). Two bounded
fix attempts (return to the measured entry spot; hold the measured distance from the door) left A at 0.75 and B at 0.5.

## Hardware and sources
- Ives 481 chain door guard, from the maker's brochure PDF (read directly): "Door Plate: 3-3/8" Long x 1-7/16" Wide";
  "Chain Holder: 1-10/16" High x 3/4" Wide"; "Chain Length: 4-3/4""; the holder "maintains chain in stationary
  position when door guard is not in use" (so the chain starts parked, it does not dangle).
- No dimensioned source exists for slot, keyhole or stud (searched); those are estimates from a 201 px photo.
- Aids: links do not collide with each other; stud and links carry extra inertia with weight cancelled; the holder's
  opening is modelled as a keyhole (a guess); cut-down door section.

## Lessons
- A part pinched between two pads and dragged in a slot shifts in the fingers by a millimetre or two; a task with
  0.5 mm clearances cannot be done open loop on two layouts.
- A chain hanging from a pinched part takes up slack running down the pad; grasp so that it hangs clear.
- Check the product photo for how the part is stored before designing ("the chain dangles" was wrong).
