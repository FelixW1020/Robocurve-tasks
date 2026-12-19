import json, sys
T = '/Users/felixwang1020/wt-vein/tasks/insert-a-needle-into-a-training-arms-vein'
tm = open('/private/tmp/claude-501/-Users-felixwang1020/60228438-ada4-4858-abdf-a8c59bb2f796/scratchpad/vein/README.tmpl').read()
doc = json.load(open(T + '/task.json'))
dream = open('/private/tmp/claude-501/-Users-felixwang1020/60228438-ada4-4858-abdf-a8c59bb2f796/scratchpad/vein/dream.txt').read().strip()
timing = open('/private/tmp/claude-501/-Users-felixwang1020/60228438-ada4-4858-abdf-a8c59bb2f796/scratchpad/vein/timing.txt').read().strip()
demo = '''The right hand anchors and the left hand sticks. The right hand's closed fingertips lean 45 degrees toward the wrist
and press on the forearm 13 cm below the crease. The left hand takes the holder from above, across the barrel,
fingers pointing straight down; with the needle pointing up the arm it leans 25 degrees, so that the needle is 25
degrees below level and the hub's mark is up.

| Step (layout A) | What happens |
|---|---|
| 90 | The right hand's fingertips are on the forearm: the vein is held. |
| 115 | The left hand, having corrected for its sag over the cradle, has closed on the barrel. |
| 140 | The holder is lifted 10 cm out of its cradle. |
| 215 | It is over the arm, tipped: the needle points up the arm, 25 degrees below level. |
| 260 | The tip is 2 cm short of the skin on the needle's own line. |
| 325 | The needle has gone in along that line (it crossed the skin at 24.6 degrees, bevel 0.9 degrees off, 0.6 mm from the vein's line and 1.3 mm past the crease); the tip is in the vein: 0.5. |
| 355 | The tip has been still for a second, 3.1 mm under the skin and 0.5 mm from the vein's line: 1.0. |
| 372 | Full score has held for 1 s: the trial ends as a success. |

Layout B: the same steps to 325 (crossing at 24.5 degrees, 0.5 mm from the line), 1.0 at 375 with the tip 2.5 mm
under the skin, success at 393. Steps are read from a trace kept every five steps. In both runs the needle's nearest
approach to the right gripper was 46 mm, and it touched nothing before the skin.

The tip is sent 4.0 mm under the skin and ends 2.5 to 3.1 mm under it: the holder sits about a millimetre back in
the fingers from where the plan has it. The vein is 1.5 to 5.5 mm under the skin, so that is inside it with 1 mm to
spare on the shallow side. Once the needle is in, the left hand's command is left alone; while the hand was still
correcting for sag there, in a first run, the tip wandered a millimetre and ended up through the far wall.'''
controls = '''| Run | Score | What happened |
|---|---|---|
| `--mode still` | 0.0 | Nothing moves (200 steps). |
| `--mode noanchor` (the same stick, the right hand left at rest) | 0.25 | A good stick at 24.6 degrees, but the vein was not held when the tip reached it (step 325): it is 5 mm aside and the tip, 3.1 mm under the skin, is not in it. |
| `--mode release` (the right hand lifts off as soon as the needle is in) | 0.75 | In the vein at step 325; the fingertips left the skin by step 345; still from step 355. |
| `--mode steep` (the same stick at 45 degrees) | 0.0 | The needle went in at 44.8 degrees: a bad stick (void from step 326). |
| `--mode through` (18 mm of needle at 25 degrees) | 0.0 | In the vein at step 315, through its far wall at step 326, ending 6.5 mm under the skin. |
| `VEIN_BEVEL=down` (the holder starts turned over; the same moves) | 0.0 | The needle went in with its bevel 179 degrees off: a bad stick (void from step 321). |

The first version of the release run let go 1.5 s after the needle was in; by then the trial had already ended as a
success (step 372), so the run above lets go at once.'''
arm = ('upper arm 8.4 cm across at the elbow to 10 cm, 27 cm long, with a 2 cm shoulder cap; elbow 8.4 cm, level for 6 cm '
       'either side of the crease; forearm narrowing to 5.8 cm at the wrist over 19 cm; a flat hand 18 cm long, 2.6 cm thick, with a thumb')
vals = {"TESTS": "21", "LIMIT": "600", "LIMIT_S": "30", "INSTRUCTION": doc["instruction"], "TIMING": timing, "DEMO": demo,
        "CONTROLS": controls, "DREAM": dream, "ARM_SIZES": arm,
        "FOUR_TUBES": '"Fill four tubes and tick each one off" (accepted) fills sample tubes with a transfer pipette and keeps count; no\n  needle and no arm.'}
for k, v in vals.items():
    assert "{" + k + "}" in tm, k
    tm = tm.replace("{" + k + "}", v)
assert "{" not in tm.replace("{LIMIT", ""), [l for l in tm.split("\n") if "{" in l]
open(T + '/README.md', 'w').write(tm)
print(len(tm.split("\n")), "lines; longest", max(len(l) for l in tm.split("\n")))
