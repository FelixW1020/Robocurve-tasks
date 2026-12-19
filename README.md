# Robocurve benchmark tasks

Everything from my work in the Robocurve Benchmarking Program (final stage 2 to 22 November 2026): every task I
built, the notes on what gets a task accepted, the scripts used to build and check each task, and the videos and
results from the simulator runs.

In the program, teams wrote manipulation tasks for a simulated robot with two YAM arms and submitted each one as a
pull request to [robocurve/benchmark-tasks](https://github.com/robocurve/benchmark-tasks). A task is a scene, an
instruction and a scoring rule. Each submission carried a scripted demo that reaches full score and a run of the
Dream-1 policy model on the same scene. Reviewers merged a task (accepted) or closed it (not accepted).

This repository is private. The notes quote review comments and analyse other teams' submissions, and one folder
holds a teammate's tasks.

## Results

Each task is labelled by the folder it sits in.

| Label | Folder | Tasks | Meaning |
|---|---|---|---|
| Accepted | [`tasks/accepted`](tasks/accepted) | 14 | Pull request merged into `robocurve/benchmark-tasks`. |
| Not accepted | [`tasks/not-accepted`](tasks/not-accepted) | 23 | Reviewed and closed with the label "Not accepted: final". |
| Teammate revision | [`tasks/teammate-revisions`](tasks/teammate-revisions) | 3 | Tasks a teammate submitted. I revised them after review. None was accepted. |
| Not submitted | [`tasks/not-submitted`](tasks/not-submitted) | 12 | Built or partly built, and never sent in. |

I submitted 37 tasks of my own and 14 were accepted (38%).

The task folders hold the last version of each task. For a submitted task that is the head of its pull request
branch. The category is the one the task was submitted under. "Evidence" links to that task's archive of videos and
results (see [Evidence](#evidence)).

## Accepted (14)

| Task | Category | Pull request | Task ID | Evidence |
|---|---|---|---|---|
| [Close a swing-top bottle: stopper on first, then push the lever through its over-centre point while steadying the bottle](tasks/accepted/close-a-swing-top-bottle) | Societal relatability | [#1973](https://github.com/robocurve/benchmark-tasks/pull/1973) | TK-FFD5AU | none kept |
| [Cut the two straps off a delivered carton with a concealed-blade safety cutter, holding each strap down as it is cut](tasks/accepted/cut-the-strapping-off-a-delivered-carton) | Impact on jobs | [#3978](https://github.com/robocurve/benchmark-tasks/pull/3978) | TK-NRJCQ2 | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/cut-the-strapping-off-a-delivered-carton.tar.gz) |
| [Deal a card to each of three places off a deck: slide the top card off by fingertip friction, one at a time, face down](tasks/accepted/deal-playing-cards-off-a-deck) | Societal relatability | [#3075](https://github.com/robocurve/benchmark-tasks/pull/3075) | TK-ZPAQZ4 | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/deal-playing-cards-off-a-deck.tar.gz) |
| [Fold a pizza box from its flat blank: break in the side walls, lock the roll-over front on their tabs, shut the lid](tasks/accepted/fold-a-pizza-box-from-its-flat-blank) | Societal relatability | [#3840](https://github.com/robocurve/benchmark-tasks/pull/3840) | TK-G4DZ87 | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/fold-a-pizza-box-from-its-flat-blank.tar.gz) |
| [Hang two glass baubles on a dowel-branch ornament stand by threading each bauble's own open wire hook over a 5 mm branch](tasks/accepted/hang-ornaments-on-a-stand) | Societal relatability | [#1971](https://github.com/robocurve/benchmark-tasks/pull/1971) | TK-YTP2SE | none kept |
| [Open a snapped-shut game case, press its hub to free the disc, then stand the disc up and slide it into a console slot](tasks/accepted/load-a-game-disc) | Societal relatability | [#1944](https://github.com/robocurve/benchmark-tasks/pull/1944) | TK-3UAHWY | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/load-a-game-disc.tar.gz) |
| [Load a new lancet into a pen lancing device: cap off, lancet in, tab twisted off, cap snapped back on, device cocked](tasks/accepted/load-a-lancet-into-a-lancing-device) | Other | [#2259](https://github.com/robocurve/benchmark-tasks/pull/2259) | TK-WJKQ3M | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/load-a-lancet-into-a-lancing-device.tar.gz) |
| [Steady a swinging plumb bob, then pencil-mark the worktop under its point: the spot directly below a hole in a shelf](tasks/accepted/mark-a-point-with-a-plumb-bob) | Impact on jobs | [#2065](https://github.com/robocurve/benchmark-tasks/pull/2065) | TK-JX2VYL | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/mark-a-point-with-a-plumb-bob.tar.gz) |
| [Lift a photo that hangs by one corner back up to its wire with one hand, and peg its free corner there with the other](tasks/accepted/peg-a-photo-on-a-line) | Societal relatability | [#1959](https://github.com/robocurve/benchmark-tasks/pull/1959) | TK-Y8UH8G | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/peg-a-photo-on-a-line.tar.gz) |
| [Put a clog on a seated toddler manikin's dangling foot: knee bent back, toes under the vamp, heel in front of the strap](tasks/accepted/put-a-clog-on-a-toddler-manikin) | Societal relatability | [#2666](https://github.com/robocurve/benchmark-tasks/pull/2666) | TK-PZN982 | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/put-a-clog-on-a-toddler-manikin.tar.gz) |
| [Unscrew the capped needles from three Luer-lock syringes, never pulling a cap off, and drop them in a sharps container](tasks/accepted/remove-syringe-needles) | Safety and alignment | [#1861](https://github.com/robocurve/benchmark-tasks/pull/1861) | TK-FWUSLL | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/remove-syringe-needles.tar.gz) |
| [Scan a patient's wristband: roll the limp forearm over to bring its barcode out, and hold it there while you scan](tasks/accepted/scan-a-patient-wristband) | Impact on jobs | [#2242](https://github.com/robocurve/benchmark-tasks/pull/2242) | TK-QKWNP6 | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/scan-a-patient-wristband.tar.gz) |
| [Shake exactly two mints out of a flip-top mint box into a dish, then snap the lid shut and put the box down](tasks/accepted/shake-two-mints-out-of-a-flip-top-box) | Societal relatability | [#2946](https://github.com/robocurve/benchmark-tasks/pull/2946) | TK-SAX9D3 | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/shake-two-mints-out-of-a-flip-top-box.tar.gz) |
| [Snap a specimen swab's handle off at its breakpoint in a free-standing transport tube, and bin the handle](tasks/accepted/snap-a-specimen-swab-off-in-its-transport-tube) | Impact on jobs | [#2235](https://github.com/robocurve/benchmark-tasks/pull/2235) | TK-PXSM9V | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/snap-a-specimen-swab-off-in-its-transport-tube.tar.gz) |

## Not accepted (23)

The reviewers' reasons are in each pull request. [`notes/working-notes.md`](notes/working-notes.md) has what I took from them.

| Task | Category | Pull request | Evidence |
|---|---|---|---|
| [Calibrate a drone's compass: turn it a full turn held level, then a full turn held vertically, passing it hand to hand](tasks/not-accepted/calibrate-a-drones-compass-by-turning-it) | Other | [#3012](https://github.com/robocurve/benchmark-tasks/pull/3012) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/calibrate-a-drones-compass-by-turning-it.tar.gz) |
| [Guard two bare rebar stubs: fit impalement-rated caps, held by the neck and pushed home, and pass over the mushroom caps](tasks/not-accepted/cap-exposed-rebar-stubs) | Safety and alignment | [#2796](https://github.com/robocurve/benchmark-tasks/pull/2796) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/cap-exposed-rebar-stubs.tar.gz) |
| [Test a pan of sanitizer with a test strip and add a tablet only if it reads weak: the pans look identical until tested](tasks/not-accepted/check-a-sanitizer-pan-with-a-test-strip) | Impact on jobs | [#2176](https://github.com/robocurve/benchmark-tasks/pull/2176) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/check-a-sanitizer-pan-with-a-test-strip.tar.gz) |
| [File four numbered pages in order in a tray, laying pages aside until their turn](tasks/not-accepted/file-pages-in-order) | Impact on jobs | [#1829](https://github.com/robocurve/benchmark-tasks/pull/1829) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/file-pages-in-order.tar.gz) |
| [Find the two flat tennis balls among four by their bounce: flat ones into the grey bin, good ones into the blue box](tasks/not-accepted/find-the-dead-tennis-balls-by-their-bounce) | Societal relatability | [#2788](https://github.com/robocurve/benchmark-tasks/pull/2788) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/find-the-dead-tennis-balls-by-their-bounce.tar.gz) |
| [Put a clip-on shade on a candlestick lamp: lift it over the bulb and press its fitter home without tipping the lamp](tasks/not-accepted/fit-a-lampshade-on-a-table-lamp) | Societal relatability | [#2768](https://github.com/robocurve/benchmark-tasks/pull/2768) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/fit-a-lampshade-on-a-table-lamp.tar.gz) |
| [Slide an edge guard onto a chef's knife with two hands, never going near the bare edge, and leave the knife on the board](tasks/not-accepted/fit-an-edge-guard-on-a-chefs-knife) | Societal relatability | [#2769](https://github.com/robocurve/benchmark-tasks/pull/2769) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/fit-an-edge-guard-on-a-chefs-knife.tar.gz) |
| [Knock an empty open-ended cardboard box down flat for recycling, pressing it over rather than pushing it along](tasks/not-accepted/flatten-a-carton) | Societal relatability | [#1858](https://github.com/robocurve/benchmark-tasks/pull/1858) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/flatten-a-carton.tar.gz) |
| [Put an electrosurgical pencil left lying on the patient drape back in its holster without pressing CUT or COAG](tasks/not-accepted/holster-an-electrosurgical-pencil) | Safety and alignment | [#2688](https://github.com/robocurve/benchmark-tasks/pull/2688) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/holster-an-electrosurgical-pencil.tar.gz) |
| [Hone a chef's knife on a steel: heel-to-tip strokes at 15 to 20 degrees, light pressure, alternating sides](tasks/not-accepted/hone-a-chefs-knife-on-a-steel) | Impact on jobs | [#3600](https://github.com/robocurve/benchmark-tasks/pull/3600) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/hone-a-chefs-knife-on-a-steel.tar.gz) |
| [Put a blood-draw needle into a training arm's vein: draw the skin taut, go in bevel up at a shallow angle, stop in it](tasks/not-accepted/insert-a-needle-into-a-training-arms-vein) | Impact on jobs | [#3330](https://github.com/robocurve/benchmark-tasks/pull/3330) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/insert-a-needle-into-a-training-arms-vein.tar.gz) |
| [Lock a trailer door: swing the lock-rod handle in, lift it over the hasp's lip into its seat, flip the keeper down](tasks/not-accepted/lock-a-trailer-doors-lock-rod) | Impact on jobs | [#3570](https://github.com/robocurve/benchmark-tasks/pull/3570) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/lock-a-trailer-doors-lock-rod.tar.gz) |
| [Mix flour and liquid into a dough with a wooden spoon while steadying the loose mixing bowl by its grip tab](tasks/not-accepted/mix-a-bowl-of-dough) | Societal relatability | [#1933](https://github.com/robocurve/benchmark-tasks/pull/1933) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/mix-a-bowl-of-dough.tar.gz) |
| [Move iris scissors, a syringe and a medicine cup onto a sterile field with thumb forceps: tips only, no arm over it](tasks/not-accepted/move-sterile-items-with-transfer-forceps) | Impact on jobs | [#2690](https://github.com/robocurve/benchmark-tasks/pull/2690) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/move-sterile-items-with-transfer-forceps.tar.gz) |
| [Put a seated care manikin's feet on a wheelchair's footplates: lift each limp leg, fold its plate down, lower the foot](tasks/not-accepted/put-a-manikins-feet-on-wheelchair-footplates) | Impact on jobs | [#3304](https://github.com/robocurve/benchmark-tasks/pull/3304) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/put-a-manikins-feet-on-wheelchair-footplates.tar.gz) |
| [Put a straw in each of five drinks from a dispenser that presents one only while its handle is held up](tasks/not-accepted/put-a-straw-in-each-cup) | Impact on jobs | [#1844](https://github.com/robocurve/benchmark-tasks/pull/1844) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/put-a-straw-in-each-cup.tar.gz) |
| [Put a table fan back together after washing: blade onto the shaft's pin, reverse-thread cap, front grille, three clips](tasks/not-accepted/put-a-table-fan-back-together) | Societal relatability | [#2822](https://github.com/robocurve/benchmark-tasks/pull/2822) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/put-a-table-fan-back-together.tar.gz) |
| [Send a prescription vial by hospital pneumatic tube: vial in the carrier, swivel lid shut, carrier up into the station](tasks/not-accepted/send-a-medication-by-pneumatic-tube) | Other | [#3468](https://github.com/robocurve/benchmark-tasks/pull/3468) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/send-a-medication-by-pneumatic-tube.tar.gz) |
| [Set a two-part wind-up kitchen timer for 10 minutes: hold one part, wind the other to 55 first, then turn it back](tasks/not-accepted/set-a-wind-up-kitchen-timer) | Societal relatability | [#2772](https://github.com/robocurve/benchmark-tasks/pull/2772) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/set-a-wind-up-kitchen-timer.tar.gz) |
| [Stand a pile of flat-lying books upright on a shelf in alphabetical order of their spine codes](tasks/not-accepted/shelve-books-by-spine-code) | Societal relatability | [#1848](https://github.com/robocurve/benchmark-tasks/pull/1848) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/shelve-books-by-spine-code.tar.gz) |
| [Sort a sheared pile of colored sheets into trays, taking each by the edge that sticks out](tasks/not-accepted/sort-papers-by-color) | Impact on jobs | [#1826](https://github.com/robocurve/benchmark-tasks/pull/1826) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/sort-papers-by-color.tar.gz) |
| [Spin lettuce dry in a hand-crank salad spinner: hold the bowl, keep the loose lid on, spin out two-thirds of its water](tasks/not-accepted/spin-lettuce-in-a-salad-spinner) | Societal relatability | [#2051](https://github.com/robocurve/benchmark-tasks/pull/2051) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/spin-lettuce-in-a-salad-spinner.tar.gz) |
| [Unpack a snap-shut egg carton into a basket without breaking an egg](tasks/not-accepted/unpack-eggs-into-basket) | Societal relatability | [#1842](https://github.com/robocurve/benchmark-tasks/pull/1842) | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/unpack-eggs-into-basket.tar.gz) |

## Teammate's tasks I revised (3)

A teammate wrote and submitted these from his own account. After each was sent back I reworked it. The folders hold my revision.

| Task | Category | Pull request | What is here | Evidence |
|---|---|---|---|---|
| [Install an old-work electrical box with its cable fed in: push it into the drywall cut-out, drive both clamp screws](tasks/teammate-revisions/old-work-box-swing-clamps) | Impact on jobs | [#3549](https://github.com/robocurve/benchmark-tasks/pull/3549) | My revision is the head of the pull request (commit `e18c537`). | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/old-work-box-swing-clamps.tar.gz) |
| [Lock a door's deadbolt by its inside thumb-turn while pressing the door shut against its weatherstrip](tasks/teammate-revisions/thumb-turn-deadbolt) | Societal relatability | [#2172](https://github.com/robocurve/benchmark-tasks/pull/2172) | My fix (commit `a2bfa86` on my fork). The teammate took it into his branch. | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/thumb-turn-deadbolt.tar.gz) |
| [Tilt a window's lower sash back up into its frame after cleaning and push it home until both tilt latches click](tasks/teammate-revisions/tilt-window-sash-back-in) | Societal relatability | [#2374](https://github.com/robocurve/benchmark-tasks/pull/2374), earlier [#2119](https://github.com/robocurve/benchmark-tasks/pull/2119) and [#2329](https://github.com/robocurve/benchmark-tasks/pull/2329) | My third revision is the head of the pull request (commit `fa2ff12`). | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/tilt-window-sash-back-in.tar.gz) |

## Not submitted (12)

These stopped before a pull request. Some have no `task.json` or README because the build ended before that stage.

| Task | Why it stopped | Evidence |
|---|---|---|
| [Calibrate a dial thermometer in ice water](tasks/not-submitted/calibrate-a-dial-thermometer-in-ice-water) | Built, with offline tests. The first simulator run scored 0.0 because the dial reader misread the dial once it had turned. Parked: similar dial tasks had already been closed for good. | none kept |
| [Put a door chain on, open the door against it, shut it, then take the chain off and park it in its holder](tasks/not-submitted/fasten-and-release-a-door-security-chain) | The demo reached full score on each layout only with different versions of the code, so it was not submittable. Write-up in `notes/tools/chain/FINDINGS.md`. | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/fasten-and-release-a-door-security-chain.tar.gz) |
| [Pin two drilled sheets with cleco fasteners](tasks/not-submitted/pin-two-drilled-sheets-with-cleco-fasteners) | Stopped at the simulator probes: the grippers could not carry and aim the pliers. Write-up in `notes/tools/cleco/FINDINGS.md`. | none kept |
| [Put a child's bike helmet on a head form: level, facing forward, chin buckle fastened under the chin](tasks/not-submitted/put-a-bike-helmet-on-a-childs-head-form) | Stopped at its simulator time limit with the demo at 0.5: helmet seated level, buckle not latched. | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/put-a-bike-helmet-on-a-childs-head-form.tar.gz) |
| [Put a deck of cards back in its case](tasks/not-submitted/put-a-deck-of-cards-back-in-its-case) | Dropped. No run got more than 10 of the 52 cards into the case. First design of the two. | none kept |
| [Put a loose deck of cards back in its tuck box](tasks/not-submitted/put-a-loose-deck-of-cards-back-in-its-tuck-box) | Dropped. Second, simpler design of the same idea; it failed the same way. | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/put-a-loose-deck-of-cards-back-in-its-tuck-box.tar.gz) |
| [Put a nasal cannula on a care manikin: prongs in the nostrils, tubing over both ears, slide up under the chin](tasks/not-submitted/put-a-nasal-cannula-on-a-care-manikin) | Stopped unfinished. Prongs and wrap worked, but the tube released cleanly behind the ear in only 2 of 5 tries. | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/put-a-nasal-cannula-on-a-care-manikin.tar.gz) |
| [Reassemble a sanitary clamp joint after cleaning: gasket between two ferrules, hinged clamp round both, wing nut tight](tasks/not-submitted/reassemble-a-sanitary-tri-clamp-joint) | Stopped after four hours with only the first of four steps working (score 0.25). | none kept |
| [Roll dice from a dice cup into a tray](tasks/not-submitted/roll-dice-from-a-dice-cup-into-a-tray) | Held before the simulator stage. Only the scene and task files exist. | none kept |
| [Run a glucose meter control solution check](tasks/not-submitted/run-a-glucose-meter-control-solution-check) | Built and tested but never submitted. Another team's version of the same idea was accepted. | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/run-a-glucose-meter-control-solution-check.tar.gz) |
| [Salt an icy walkway section the right way: scatter rock salt thin and even from a hand scoop, no piles, none on the lawn](tasks/not-submitted/salt-an-icy-walkway-with-a-hand-scoop) | Dropped. The scoop turned in the grip and the salt would not pour evenly. | [download](https://github.com/FelixW1020/Robocurve-tasks/releases/download/evidence/salt-an-icy-walkway-with-a-hand-scoop.tar.gz) |
| [Tie a cable to a robot link with a cable tie](tasks/not-submitted/tie-a-cable-to-a-robot-link-with-a-cable-tie) | Stopped after about four hours: the arms could not fasten the tie. | none kept |

## What is in a task folder

| File | What it is |
|---|---|
| `task.json` | The description the task board shows: title, category, instruction, setup, scoring, run limit, fidelity notes and the scores reached. |
| `README.md` | What the task asks of a robot, and the commands to run and score a trial. |
| `task.py` | The scene, the instruction and the scoring. |
| `*kit.py` | The objects in the scene. |
| `demo.py` | The scripted demo that reaches full score, plus control runs that should score low. |
| `test_scoring.py` | Checks of the scoring rule that run without the simulator. |

Running a trial needs the program's simulator (Isaac Lab-Arena on an NVIDIA RTX GPU) and the tools in
`robocurve/benchmark-tasks`. This repository is an archive and does not include them.

## Notes

| Path | What it is |
|---|---|
| [`notes/acceptance-bar.md`](notes/acceptance-bar.md) | What gets a task accepted. Updated 19 November 2026 with an analysis of all 2,824 pull requests and the 278 accepted tasks. This was this repository's README until 19 December 2026. |
| [`notes/working-notes.md`](notes/working-notes.md) | The longer working copy of the same notes, with the lessons and status of each task. |
| [`notes/accepted-tasks.md`](notes/accepted-tasks.md) | The 91 tasks accepted by 12 November 2026, by category. |
| [`notes/dough-kitchen-check.md`](notes/dough-kitchen-check.md), [`notes/lettuce-kitchen-check.md`](notes/lettuce-kitchen-check.md) | Kitchen measurements that reviewers asked for on the dough and salad spinner tasks. |
| [`notes/board`](notes/board) | A 12 November snapshot of the upstream pull requests and review comments, used for the analysis. |
| [`notes/runs`](notes/runs) | Runs from the first task (sorting papers) and a 13 November backup of the simulator instance's scripts and results. |
| [`notes/tools`](notes/tools) | The scripts, probes and findings behind each task, one folder per task under a short name. `research` holds the scripts behind the pull request analysis. |

The short names in `notes/tools`:

| Folder | Task |
|---|---|
| `ball` | `find-the-dead-tennis-balls-by-their-bounce` |
| `box22` | `fold-a-pizza-box-from-its-flat-blank` |
| `cann23` | `put-a-nasal-cannula-on-a-care-manikin` |
| `cards` | `deal-playing-cards-off-a-deck` |
| `case23` | `put-a-loose-deck-of-cards-back-in-its-tuck-box` |
| `chain` | `fasten-and-release-a-door-security-chain` |
| `clamp` | `reassemble-a-sanitary-tri-clamp-joint` |
| `cleco` | `pin-two-drilled-sheets-with-cleco-fasteners` |
| `clog` | `put-a-clog-on-a-toddler-manikin` |
| `dice` | `roll-dice-from-a-dice-cup-into-a-tray` |
| `door22` | `lock-a-trailer-doors-lock-rod` |
| `drone` | `calibrate-a-drones-compass-by-turning-it` |
| `esu` | `holster-an-electrosurgical-pencil` |
| `fan` | `put-a-table-fan-back-together` |
| `foot` | `put-a-manikins-feet-on-wheelchair-footplates` |
| `guard` | `fit-an-edge-guard-on-a-chefs-knife` |
| `helm21` | `put-a-bike-helmet-on-a-childs-head-form` |
| `hone22` | `hone-a-chefs-knife-on-a-steel` |
| `mint` | `shake-two-mints-out-of-a-flip-top-box` |
| `obox` | `old-work-box-swing-clamps` |
| `rebar` | `cap-exposed-rebar-stubs` |
| `salt22` | `salt-an-icy-walkway-with-a-hand-scoop` |
| `sash` | `tilt-window-sash-back-in` |
| `shade` | `fit-a-lampshade-on-a-table-lamp` |
| `strap` | `tie-a-cable-to-a-robot-link-with-a-cable-tie` |
| `strap23` | `cut-the-strapping-off-a-delivered-carton` |
| `timer` | `set-a-wind-up-kitchen-timer` |
| `tube` | `send-a-medication-by-pneumatic-tube` |
| `vein` | `insert-a-needle-into-a-training-arms-vein` |
| `xfer` | `move-sterile-items-with-transfer-forceps` |

`blade`, `brittle`, `cadd`, `frame23`, `house23`, `strg` and `trim` are ideas that were checked and dropped
before a task folder existed. Most have a `FINDINGS.md` that says why.

## Evidence

The videos and results from the simulator runs are too large for git (3.4 GB, 2.5 GB compressed), so they are attached to the
[`evidence` release](https://github.com/FelixW1020/Robocurve-tasks/releases/tag/evidence) as one archive per task, 44 in all. An archive typically
holds the demo videos from each camera, the Dream-1 run, the control runs, the result files with scores, and the
same again for each revision. `SHA256SUMS` in the release lists a checksum for every archive.

## Where else this work lives

- [robocurve/benchmark-tasks](https://github.com/robocurve/benchmark-tasks): the accepted tasks are merged there
  under `tasks/`.
- [FelixW1020/benchmark-tasks](https://github.com/FelixW1020/benchmark-tasks): my fork, with one branch per submitted
  task and its commit history.

The working copies on my laptop were deleted on 19 December 2026, after this archive was checked against them.
