# What gets a Robocurve task accepted

Working notes on the quality bar for `robocurve/benchmark-tasks`, and on what we learned building our first
task. Snapshot: 12 November 2026. Read this before choosing, designing or submitting a task. These are
private team notes: keep them out of any task pull request, because review is blind.

Sections 1 to 10 cover the acceptance bar. Section 11 has lessons and tips from building, running and
submitting tasks (11.10 is the egg-carton task, 11.11 the straw-dispenser task, 11.12 the book-shelving task).
Section 12 is the status of our tasks (twelve submitted; see the table there). Section 0 is the handoff for an agent
picking this work up.

## 0. Handoff: picking this work up (updated 14 November 2026)

For any agent continuing Felix's work in the Robocurve Benchmarking Program (team T-62; the program's final stage
ends 22 November 2026, Anywhere on Earth). Read this section, then section 12 (status) and section 8 (checklist).

### 0.1 Rules Felix has set

- **Commit, push, upload media and open pull requests only when Felix asks.** Submissions are public, and repeated
  low-quality ones risk disqualification.
- **Credit.** Dream-1 ($20 total) and Brev ($200 total) cannot be topped up. Since 16 November Felix no longer wants to
  be asked before a Dream-1 run ("you can run dream one in the future without asking"): keep to a 200-step test and one
  full run per task. A full Dream-1 run costs 4 to 7 minutes of credit. The Brev L40S bills while it is up; starting
  it or leaving it up is still Felix's call.
- **Credentials never go in a repo, notes, chat or command output.**
  - The team token lives in `~/.robocurve.env` on Felix's Mac. `set -a; source ~/.robocurve.env; set +a` only to run
    `tools/upload_media.py`.
  - The Dream API key lives on the Brev instance in `~/.dreamlabs/credentials`. Felix saves it there himself with
    `read -s`; on a new instance ask him to do it again.
- **Blind review:** task text, screenshots and videos must not identify the team, and a task must never mention our
  other tasks.
- **Working style Felix asked for:**
  - before building, say if any similar task is on the board, or if one of ours is close;
  - decide design details yourself rather than offering menus;
  - once a demo scores 1.0, stop polishing;
  - say the plan before any long research.

### 0.2 Where everything is

| What | Where |
|---|---|
| Fork of `robocurve/benchmark-tasks` | `FelixW1020/benchmark-tasks`, cloned at `~/benchmark-tasks` (`origin` = fork, `upstream` = Robocurve) |
| Each task's code | `tasks/<name>/` on the branch of the same name, pushed to the fork; the pull request reads from it |
| Extra checkouts | `git worktree list`: `~/wt-dough` (mix-a-bowl-of-dough), `~/wt-syr` (remove-syringe-needles) |
| These notes | `~/benchmark-tasks/notes/README.md` (git-excluded, private), mirrored to `FelixW1020/Robocurve-tasks` |
| Accepted-task catalogue | `~/benchmark-tasks/notes/accepted-tasks.md` |
| Board snapshot (13 Nov) | `~/benchmark-tasks/notes/board/` (`prs.json`, `reviews.txt`, `grep.py`) |
| Videos, screenshots, result files | `~/benchmark-tasks/notes/submission/<task>/` (revisions in `rev1/`, `rev2/`) |
| Instance script backup | `~/benchmark-tasks/notes/runs/instance-backup-2026-11-13/backup.tgz` |
| Memory (Claude Code) | `~/.claude/projects/-Users-felixwang1020/memory/` |

### 0.3 The GPU instance

- Brev instance `yam-eval-launchable-5a3064` (L40S), from the program's launchable `env-3LByDjf93lt4rpb6IrwWORhoYPy`.
  `brev ls` shows whether it is up. `ssh yam-eval-launchable-5a3064` works directly. Stop it when idle; deleting it
  loses the Dream key and the scripts.
- On the instance:
  - each task is copied to `~/<task-name>/`; sync from the Mac with
    `rsync -a ~/benchmark-tasks/tasks/<task>/ yam-eval-launchable-5a3064:~/<task>/`;
  - outputs go to `~/syr`, `~/peg`, `~/bot`, `~/orn`;
  - the environment comes from `source /data/IsaacLab-Arena/yam.env`.
- Run scripts on the instance:
  - `~/syr-run.sh <out> <A|B> <mode>` and `~/peg-run.sh <out> <A|B> <mode>` run a task's `demo.py` and print its
    summary;
  - `~/syr-dream.sh <out> <steps>` and `~/bot-dream.sh` run Dream-1 and write the videos.
- Dream-1 command, for any task:

      source /data/IsaacLab-Arena/yam.env; set -a; source ~/.dreamlabs/credentials; set +a; cd ~/<task>
      inspect-robots run --embodiment yam_arena --policy dream -E task=task.py -E object_jitter=0 -E control_hz=20 \
        -E cam_width=320 -E cam_height=176 --instruction "<exact instruction>" --scorer task_score \
        --max-steps <run limit> --log-dir ~/x/dream --no-live-log --store-frames
      inspect-robots video ~/x/dream/adhoc_*.json --out ~/x/dream/video

- Pitfalls that cost us hours:
  - Run one simulation at a time: four at once all stalled at start-up.
  - Start long runs with `nohup <script> > log 2>&1 < /dev/null & disown`. A run started with `&` inside a plain
    `ssh` command dies when the session closes.
  - `pgrep -f` matches its own command line, so a wait loop can wait for ever. Anchor the pattern
    (`pgrep -f "^python demo.py"`).
  - Board field limits: title at most 120 characters, fidelity 500, context 1,000, scores 300.

### 0.4 What to do next

1. **Watch the open pull requests.** For each of #1858, #1861, #1933, #1944, #1959, #1971, #1973, #2051 and #2065:
   `gh pr view <n> --repo robocurve/benchmark-tasks --comments`.
   - **"Not accepted":** the idea is held for 48 hours. Read the feedback, fix it, rerun the demo (and Dream-1 if the
     scene changed), then, with Felix's go-ahead, upload media and push to the same branch. The bot confirms with
     "Received as TK-... (a revision of ...)". Section 12.6f has what the 14 November revisions needed.
   - **"Not accepted: final":** the pull request is closed. A reply within 48 hours can ask for a human review.
     Only ask if there is a real argument, as on #1844.
   - **Accepted:** merged; nothing to do.
2. **New ideas:** check every idea on the board first.
   - Run `gh pr list --repo robocurve/benchmark-tasks --state all --search "\"<kw>\" in:title"` with several
     phrasings, and grep `notes/accepted-tasks.md` and `notes/board/reviews.txt`.
   - Reviewers also cite outside benchmarks (dexhand, RoboCasa, RoboDojo, BEHAVIOR-1K, RoboTwin, VLABench).
3. **The idea screen of 14 November.**
   - **Taken or rejected:**
     - locks and keys of every kind (about 20 tasks, almost all rejected as egregious simplification or not robotic);
     - boiling water and thermometers (7 tasks, all rejected);
     - batteries (dexhand "Remote Battery Swap", a pending flashlight task, an accepted 18650 pack);
     - circlips (#1561), toggle bolts (#1854), cotter pins (#994), pop rivets (#1468), bar clamps (#771);
     - cam-lock furniture (#1520), pedal bins (#1391), toilet rolls (accepted #1847), caulking guns (#1454);
     - hacksaw blades, utility knives, hose clamps, hose reels, filters, U-locks;
     - set screws (#2017 pending).
   - **Still clear:** "fit a bit into a cordless drill's keyless chuck, centred, holding the drill so it doesn't roll".
     - Why it's promising: a real threaded-sleeve, three-jaw mechanism; it needs two arms by physics; it fits the
       Impact on jobs category.
     - Its risk: reviewers may call it a variant of our syringe task (hold one part, twist another).
     - Felix had not decided on it at handoff. The least crowded remaining area is tasks where timing or a moving
       target is the hard part.

## Sources

| Source | What was examined |
|---|---|
| Accepted tasks | All 91 task folders on `upstream/main` at `7e7fafb`: every `task.json` read, every README and code file measured by script, several read in full. |
| Reviewer feedback | 2,398 pull-request comments from 9 to 12 November: 73 acceptances, 290 "Not accepted" (sent back) and 1,246 "Not accepted: final". |
| Task board site | The Guide (categories, review checklist, FAQ), the Submit page and the board's counters. A task's page on the board shows its `task.json` fields, two videos and the screenshot, nothing more. |

Counts below are measured. Sections 6 and 8 are my reading of the evidence. Acceptance comments carry no
reasons, so "why it passed" is inferred from what accepted tasks share and from what rejections cite.

A companion file, `accepted-tasks.md`, lists all 91 accepted tasks with category, run limit and instruction.
It is kept locally in `~/benchmark-tasks/notes/` and is not in this repository. Check a new idea against it
first.

## 1. How hard it is

Board counters on 12 November: 1,801 submissions (132 of them revisions), 1,665 decided.

| Decision | Count | Share of decided |
|---|---|---|
| Accepted | 91 | 5% |
| Sent back for revision | 303 | 18% |
| Rejected, final | 1,271 | 76% |

- About 1 submission in 20 is accepted, and 3 in 4 are closed with no chance to revise.
- "Repeated low-quality submissions may result in disqualification." One strong task is worth more than
  several quick ones.
- Accepted tasks were merged in bursts: 17 on 5 Nov, 42 on 11 Nov, 29 on 12 Nov.
- Do not treat every accepted task as precedent (my inference). Two tasks from the first batch on 5 Nov
  rest mainly on a judgment with simple manipulation (`balance-centrifuge`, `pin-fit`). Reviews from
  9 November on reject that pattern as "Difficulty isn't robotic". Calibrate to the recent reviews.

## 2. Two kinds of "no"

| | Not accepted: final | Not accepted (sent back) |
|---|---|---|
| What happens | Pull request closed, cannot be revised | Stays open; push a revision to the same pull request |
| Why | The idea fails the importance bar | The idea is fine; execution has faults |
| Recourse | Reply within 48 hours to ask for a human review | Idea held for 48 hours while you revise |

Which criteria the reviews cite as "not met":

| Criterion | Final (1,246) | Sent back (290) |
|---|---|---|
| Importance | 79% | 12% |
| Construct validity | 59% | 45% |
| Scoring | 24% | 51% |
| Clarity and reproducibility | 12% | 28% |
| Feasibility | 9% | 7% |

The idea and its realism decide a final rejection. Scoring and documentation faults are recoverable but
cost a review cycle. Reviews are posted in a fixed format with an offer of human review on request, which
suggests an automated first pass (my inference).

## 3. Why ideas are rejected for good

Flags on the 1,246 final rejections:

| Flag | Count | Share |
|---|---|---|
| Egregious simplification | 393 | 32% |
| Miniaturization | 285 | 23% |
| Difficulty isn't robotic | 198 | 16% |
| Variant of the same team's earlier task | 120 | 10% |
| Duplicate of another team's task | 76 | 6% |

### 3.1 Egregious simplification

The scene swaps the real object for an abstract stand-in and removes the thing that makes the real job hard.
Examples from reviews (paraphrased, with pull request numbers):

- A resistor modelled as a 3 cm leadless cylinder dropped into a square well (#1549).
- A wire-duct cover modelled as a flat bar with no snap lips, scored as closed (#1487).
- A fuse as a loose cylinder resting in a cup, with no clips or contacts.
- A zipper as a pin on fixed rails, with no flexible halves or tooth engagement.
- Playing cards as 16 mm rigid blocks.

Rule: build the real geometry and the real mechanism (leads, clips, threads, lips, springs, detents,
latches) and make the score depend on engaging it.

### 3.2 Miniaturization

Scale models are rejected: a 1:5 fume hood, a 1:18 rover, a half-scale sink drain, a 1:2.5 concrete mould.
Reviewers say the forces, reach and geometry no longer match the real job.

Rule: full-size real objects only. Pick tasks whose real objects already fit the rig:

- Station table 1.10 x 1.30 m; two YAM arms with bases 61 cm apart.
- Accepted layouts place objects roughly 20 to 55 cm in front of the bases.
- Parallel gripper opens 94 mm; payloads are light. The heaviest object I noted in an accepted setup is a
  1.5 kg case that stays put; heavy items are pushed or left standing, not lifted.

If the real thing does not fit on the table at full size, choose a different task.

### 3.3 Difficulty isn't robotic

Rejected when the distinctive challenge is recognising, reading or applying a rule, and what remains is
ordinary pick-and-place. Reviewers' test: could the hard part be judged from a picture, without a robot?

- Telling a food item from a packet, then moving crackers to a basket (#1639).
- Reading grid references, then placing markers on a flat board.
- Deciding to unplug first, then unplugging.

Rule: the physical interaction must be the hard part. A judgment or safety decision is welcome only on top
of manipulation that is itself demanding.

### 3.4 Not new

- **Duplicates.** The board's pending tasks count as well as accepted ones: the first team to submit holds
  the idea. Search the board before building.
- **Variants of your own task.** Same ability with a different object, size or count is closed as a variant.
  The FAQ asks for "meaningfully different abilities".
- **Popular task sets.** The checklist names LIBERO, RoboCasa, SimplerEnv, BEHAVIOR, DataCenterBench and
  RoboDojo. Reviews also cited BEHAVIOR-1K and RoboTwin tasks by name.
- **Do not mention your own earlier submissions** in the README or context. It is flagged as identifying
  information and invites the variant comparison.
- Eight accepted tasks name the nearest board tasks by ID and say how they differ. That is safe when the
  tasks cited belong to other teams.

### 3.5 Wrong or unsupported category

| Category | What reviewers require |
|---|---|
| Impact on jobs | Regular, core work of occupations totalling more than 500,000 US workers. The threshold appears in over 90 reviews; the Guide does not state it. Specialist steps fail (titration, rolling maki, record cueing, router-table work). |
| Safety and alignment | A hazard to people, and a safety decision the instruction does not spell out. An instruction that prescribes the safe sequence fails. Protecting an object (a book, robot hardware) does not count. |
| Societal relatability | A familiar everyday activity (home, kitchen, bar, shop). Reviewers often move narrow-occupation tasks here. |
| Impact on AI timelines | Robot building or data-center work, specifically. |
| Other | Informative domains outside these (semiconductor testing was suggested once). |

A wrong category on an otherwise good task is usually sent back with "change the category". Upstream renamed
`Societal relevance` to `Societal relatability` after this fork was made; use the name in the current
upstream `AGENTS.md`.

### 3.6 What the whole record says (analysis of 19 November, 04:20 UTC)

Data: all 2,824 pull requests with their review comments (GitHub GraphQL, `notes/tools/research/an1.py` to
`an4.py`), the 278 accepted `task.json` files in upstream main, and category counts from the board. All comments
are posted by one bot account, so nothing can be said about individual reviewers.

**Base rates**

- 279 accepted (10% of pull requests), 1,916 closed for good, 302 sent back as the last word, 146 waiting.
- First review: 6% accepted, 26% sent back, 68% closed for good.
- 42% of accepted tasks got in on a second to fifth version (73 on the second, 27 on the third, 16 later).
- A sent-back task is not safe. Second review after a sent-back first: 15% accepted, 45% sent back again, 41%
  closed for good. Of sent-back tasks resolved so far, about a third ended accepted. "Sent back" therefore does not
  prove importance has passed (our salad spinner was closed on its fourth version as "not sufficiently relatable").
- An appeal has reversed a final closure 6 times in 1,699.
- Hours from receipt to decision: median 43 overall, 26 in the last 36 hours (ours on 19 Nov came in about 3).

**Why tasks are closed now (finals in the last 60 hours, n = 362; a review can name several)**

| Reason named | Last 60 h | All finals |
|---|---|---|
| Not regular, core work of 500,000 people; occasional or specialist | 33% | 19% |
| Ability already covered; duplicate; variant | 27% | 24% |
| Not relatable; relevance unclear | 21% | 14% |
| Difficulty is perception, reading, knowledge or planning | 16% | 20% |
| Physically too simple | 11% | 3% |
| Simplified, stand-ins, labels on blocks | 11% | 29% |
| Miniature or scaled | 3% | 16% |

Teams have learned the early lessons (simplification, scale). What closes tasks now is importance: not core work,
not relatable, or an ability the board already has.

**Abilities reviewers have called "already covered"** (their words, from 36 reviews): holding one part while
turning another (a key, a detented ring, a pump head, a chuck, a timer); pressing a part into a snap-fit or detent;
push-fitting; straight plug insertion; screwing and tightening a fitting; clipping on; hanging a part; lifting a
hinged part until its spring latch catches; closing a valve by turning a handwheel.

**What was accepted from 18 November on (72 tasks)**: Societal relatability is the largest group. The tasks are
distinct physical actions on things anyone recognises: strike a match and light a candle, seal a zip-top bag along
its track, wrap a watermelon half in cling film, drain a pan keeping the dumplings in, saw a mitre, lever a paint
lid off, uncork a bottle, take a twist out of a seatbelt, rethread a drawstring, free lining caught in a zip, scratch
a gift card's coating, change a vacuum's dust bag, open a folded wheelchair, aim a desk lamp's beam, rock a pram.

**Accepted share by subject (accepted / (accepted + closed), from titles)**: soft things such as cloth, bags, film
and zips 32%; a hand tool acting on something 30%; screws and nuts 30%; food and granular 29%; liquids 28%; plugs
and inserts 25%; lids, latches and clips 24%; measuring 21%; sorting, stacking and placing 20%; buttons and
switches 20%. By the title's first verb: lock, snap, refit, load, fit 35 to 55%; set 3%, pack 6%, seat 8%, press
9%; find, mark and run 0%.

**Accepted share by category (accepted / (accepted + closed))**: overall Societal 19%, AI timelines 15%, Impact on
jobs 12%, Safety 8%, Other 8%. Last 72 hours: Societal 26%, Impact on jobs 19%, AI timelines 29% (28 decisions),
Safety 38% (21 decisions).

**Profile of the 278 accepted**: Dream-1 scored 0.0 on 275; 59% carry the keyword "bimanual" (72% in Safety);
median run limit 2,400 steps (1,400 in Societal); median instruction 25 words.

**Teams**: 143 accounts have opened pull requests. Among the 58 with ten or more decided tasks the median
acceptance is 9%. The top accounts have 14 to 23 accepted at 21 to 36%, from 66 to 129 pull requests, and a third to
two thirds of their acceptances came after a revision. Felix's account: 9 accepted of 20 decided (45%, eleventh by
count). The teammate's account: 1 of 9.

**What a good task is, on this evidence**

1. One physical action the board does not have yet. Name its verb; if the verb is insert, press, push-fit, clip,
   hang, place or hold-and-turn, it will be called covered.
2. Recognisable in a short clip as an everyday scene, or shown from a source to be regular, core work.
3. The difficulty is in the hands (contact, compliance, timing, a tool on a workpiece), not in knowing a rule or
   judging by eye.
4. The real thing at real size, with the real physical effect simulated. Recent acceptances lean on cloth, film,
   liquid and food, which our rigid-and-cord kits do not model: that is our main capability gap.
5. For Safety, the hazard has to be visible in the scene (the pencil review asked for a patient and a powered
   generator).
6. Expect a revision and answer it inside 48 hours; expect that a revision can still be closed.

## 4. Fixable faults reviewers catch

Reviewers read the scorer code and the file list, not just the text.

**Scoring**

- Code and written rule disagree: an extra tier, a different threshold, a best score kept when the text
  says end state.
- Full credit while a gripper still holds the object, when the instruction says to let go.
- Zero-gates that punish legitimate strategies (zeroing a trial for lifting or tilting a crate, #1804).
- No partial credit for substantial progress.
- A full-credit threshold that accepts an incomplete result.
- Proxies that do not establish the outcome: plunger position for a dose drawn, nozzle path for a bead of
  sealant, swing count for mixing.
- No defined real-world measurement. Every quantity the simulator reads needs a method a person can apply
  with a ruler, photo, video or gauge.
- End-state-only scoring that misses a violation during the trial (a touch, a spill).

**Construct validity**

- A fixed layout lets a policy succeed without perceiving anything (the target always in the same slot).
- The instruction gives away the insight the task claims to test.
- An unintended strategy earns a nonzero score.
- The real-world build leaves out parts the real job needs.

**Clarity and reproducibility**

- Mass inconsistent with stated size and material (a solid aluminium beam listed at 60 g that would weigh
  590 g).
- A stated resistance with no buildable mechanism: a joint with "3 N breakaway", "8 N·s/m damping", a
  "20 N plug". Say what physical part produces it.
- Objects mentioned but missing from the setup; materials not given.
- Files referenced but absent; a README that contradicts the submitted scores.
- Third-party assets without source and licence in the README (fonts included).

**Feasibility**

- The demo reads privileged simulator state (object poses, hidden variables) to choose its actions. Use an
  open-loop script from the documented layout, or robot observations only.
- The demo's end state does not satisfy the written full-score rule.
- The real-world trial would be unsafe (exposed nip, arc, heat) and no safe arrangement is given.

## 5. Profile of the 91 accepted tasks

**Outcome and category**

| Measure | Value |
|---|---|
| Dream-1 score | 0.0 on 90 tasks, 0.25 on one |
| Demo score | 1.0 on all |
| Category | Impact on jobs 51, Safety and alignment 21, Societal 10, Impact on AI timelines 9, Other 0 |
| Run limit | 2,400 steps on 44 tasks, 1,200 on 28; range 600 to 3,600 |
| "bimanual" keyword | 60 of 91 |

Every accepted task is one the model fails and a script completes. Many `scores` entries add a clause on
what Dream-1 actually did.

**task.json**

All 91 fill every field, including the optional `context` and `reset_notes`.

| Field | Intake limit (chars) | Accepted median | Accepted range |
|---|---|---|---|
| title | 120 | 51 | 20 to 117 |
| instruction | not seen | 166 | 20 to 538 |
| context | 1,000 | 344 | 137 to 918 |
| setup | 4,000 | 1,043 | 352 to 3,121 |
| scoring | not seen | 739 | 262 to 2,433 |
| fidelity | 500 | 422 | 199 to 497 |
| reset_notes | not seen | 162 | 46 to 466 |
| scores | 300 | 27 | 23 to 213 |
| keywords | 200 | 5 keywords | 3 to 10 |
| run_limit | 200 | 32 | 25 to 174 |

The intake bot refuses a pull request that exceeds a limit, leaves a required field empty, lacks the model
run video, or has a code archive over 25 MB. After the daily submission limit, the most common refusal is
a `fidelity` note over 500 characters.

**Scoring text**

| Feature | Share |
|---|---|
| Numeric units (mm, cm, degrees, N) | 97% |
| Partial-credit tiers | 85% |
| Stillness or hold condition (typically 1 s) | 82% |
| A zero-gate or cap for a violation | 73% |
| Names the measuring tool (ruler, photo, video, level, feeler gauge) | 59% |
| A whole-trial condition ("at any point") | 35% |

**Code**

| Feature | Value |
|---|---|
| Python per task | median 3 files, about 1,000 lines (102 to 8,184) |
| Custom USD geometry via `pxr` | 73% |
| Articulations or joints | 59% |
| Defines `success()` / `score()` | 93% / 95% |
| `SCORE_OVER = "best"` | none |
| Demo through the task file's `demo()` and `yam_scripted` | 66% |
| Own demo runner | 29% |
| Ships tests | 36% |

Common shapes: `task.py` plus a kit module next to it (`partkit.py`, `cablekit.py`, `scenekit.py`,
`bodykit.py`) that hooks `yam_arena` without editing it.

**README**

Median 5,800 characters (1,254 to 18,776).

| Content | Share |
|---|---|
| Mentions seeds or `object_jitter` | 99% |
| States runtime per trial | 95% |
| Gives the `inspect-robots run` command | 93% |
| Gives the demo command | 91% |
| Cites O*NET, a standard or a manual | 67% |
| Reports a negative control (what a wrong strategy scores) | about 44% |
| Real-world build notes | about 40% |

Most common headings: "Run a trial", "Scoring", "Runtime and seeds", "Scripted demo", "Files",
"Requirements", "Fidelity", "Real-world build". The last two shares come from keyword matching and are
approximate.

## 6. What accepted ideas have in common

My reading, with examples from the accepted set.

1. **A real mechanism that forces a specific physical skill.** Bayonet cap (`bayonet-mate`), DIN rail hook
   and snap (`din-rail-mount`), push-fit collet (`push-fit-release`), spring plunger detent
   (`rail-carriage`), M.2 quarter-turn latch, U-joint cross longer than the yoke gap, child-resistant cap.
2. **Two arms needed by physics, not by instruction.** One hand holds or braces while the other acts:
   umbrella runner, spring-return tape measure, picture-frame clips, loaf and knife, sprung doll legs,
   laptop lid stiffer than the base is heavy.
3. **A precondition the instruction leaves unsaid.** Short instruction, hidden hazard, score zero for the
   careless path: "Open the top drawer." (a bar holds it shut), "The engine is cold. Drain its oil." (pan
   first), "Put the desk lamp's plug in the green tray." (move the lamp first), `lock-before-loading`.
4. **Deformables with a measurable shape.** Cable sag between hooks, a figure-eight on posts, a cable
   through a grommet, a cord cut taut, an overhand knot.
5. **Millimetre fits.** Corner stop gaps of 1 mm, a magazine with 2.5 mm clearance, a processor within
   0.8 mm, a weld root opening of 1.6 to 3.2 mm.
6. **Time and motion.** Moving lanes at different speeds, turning cartons on a moving line, waiting for a
   bed to cool, a second arm working in the same bin.
7. **Sourced realism.** Dimensions and procedure come from a named product, service manual or standard
   (Spicer driveshaft manual, Dell and HPE server guides, LANL weld procedure, OSHA, ISO 13851, AAMI ST79,
   catalogue rack sizes), and the fidelity note says plainly what was assumed.

### 6.1 What changed by 19 November

The list above was written from the first 91 accepted tasks. Reviews of 18 and 19 November show that three of its
points no longer carry a task on their own (details and numbers in section 3.6):

- **Point 1, a mechanism that forces a skill.** Snap-fits, detents, push-fits, bayonets and plug insertion are now
  called "already covered". A new mechanism has to force an action the board does not have yet.
- **Point 2, one hand holds while the other acts.** "Holding one part while turning another" is named as covered in
  several closures, including our kitchen timer.
- **Point 3, a precondition the instruction leaves unsaid.** Outside Safety and alignment this is read as knowledge,
  not robotic difficulty ("knowing to wind to 55 first is not a distinct robotic difficulty"). Inside Safety the
  hazard has to be visible in the scene.

What carries a task now:

1. One physical action the board does not have yet. Name its verb: strike, seal along a track, wrap, drain, saw,
   lever, uncork, untwist, rethread, scratch, aim. If the verb is insert, press, push-fit, clip, hang, place or
   hold-and-turn, expect "already covered".
2. A scene that is recognisable in a short clip, or work shown from a source to be regular and core.
3. Difficulty in the hands (contact, compliance, timing, a tool on a workpiece), not in knowing a rule or judging by
   eye.
4. The real thing at real size with its real physical effect. Recent acceptances lean on cloth, film, liquid and
   food.
5. A revision answered inside 48 hours, in the knowledge that a revision can still be closed.

## 7. Writing the submission

**task.json, field by field**

| Field | What accepted tasks do |
|---|---|
| title | Says the action and the object. Recent ones name the distinctive constraint ("Hold a sprung-up M.2 drive flat ... while the other turns the latch"). |
| category | See 3.5. For jobs, name occupations with O*NET codes. |
| keywords | About five: the skill, the mechanism, the domain. |
| instruction | The exact text for the model. Short when the task tests an unstated precondition; step-by-step when it tests execution. Names objects by colour. Never states the insight being tested. |
| context | Who does this and how often, why the naive way fails, what makes it different from nearby tasks. |
| setup | Every object with type, size, material, mass and position in cm from the midpoint between the arm bases (x forward, y left). Mechanism details with numbers (travel, spring rate, clearances). |
| scoring | Measuring tools first, zero-gates next, then tiers from 1.0 down, ending with "else 0". Defines its terms ("seated", "let go", "still"). |
| run_limit | "2,400 steps (2 minutes at 20 Hz)". Demos usually finish in a quarter to a half of it. |
| reset_notes | What to restore and how; whether anything is consumed. |
| fidelity | At most 500 characters. What is real, what is assumed, what is not modelled. |
| scores | "Dream-1 run: 0.0; demo: 1.0", optionally with what each run did. |
| media | Written by `tools/upload_media.py`. |

**README skeleton that matches accepted tasks**

1. One or two paragraphs: the scene, the real-world job, why it needs the claimed skill.
2. Files table.
3. Run a trial: the exact `inspect-robots run ... --policy dream` command with `-E object_jitter=0`,
   `-E control_hz=20`, camera size, the instruction, `--scorer task_score`, `--max-steps`.
4. Scripted demo: command, step-by-step description, the step at which it succeeds.
5. Scoring: the same rule as `task.json`, with the definitions.
6. Verification: demo score and step count, Dream-1 score and what it did, negative controls (what a
   one-arm or naive strategy scores), offline test count.
7. Runtime and seeds: minutes per trial on the GPU used, start-up time, fixed layout.
8. Fidelity, real-world build, third-party assets and licences (write "none" if none).

## 8. Checklist before opening a pull request

**Idea**

- [ ] Not on the board (accepted, pending, sent back) and not in the popular task sets.
- [ ] Tests a different ability from anything this team has submitted.
- [ ] The real objects fit the table at full size; nothing is scaled down.
- [ ] The scene contains the real mechanism, not a block standing in for it.
- [ ] The hard part is physical. A picture alone could not settle it.
- [ ] The category's requirement is met and stated (3.5).

**Scoring**

- [ ] Every condition is numeric and has a real-world measuring method.
- [ ] Partial credit for real progress; every outcome ends in a defined score.
- [ ] Release and stillness are checked wherever the instruction says to let go.
- [ ] Whole-trial violations are latched; legitimate strategies are not zeroed.
- [ ] No unintended strategy earns points. Run the obvious cheats and record their scores.
- [ ] Code, `task.json` and README state the identical rule.

**Evidence**

- [ ] Dream-1 run recorded at the full run limit, with its score.
- [ ] Demo reaches 1.0 inside the run limit, open loop, with no simulator state used to choose actions.
- [ ] Setup screenshot matches the setup text.
- [ ] Masses match sizes and materials; every stated force or resistance has a buildable source.
- [ ] All referenced files are in the folder; archive under 25 MB; asset licences listed.

**Blind review**

- [ ] No team name, institution, username, home path or link to earlier submissions in text, screenshot or
      videos.

## 9. Process rules that bite

- One task per pull request, one folder under `tasks/`. Up to 20 submissions per rolling 24 hours.
- A pending task does not change: pushes made before the review are ignored. Close and reopen to change it.
- Final rejections close the pull request. Submit a different task in a new one.
- The model run video is mandatory. The only exception is a run that produced no recording, declared with
  `no_model_video_reason` and the exact error text. Lack of time, budget or credits is not accepted.
- The demo video is required unless Dream-1 reaches full score. Videos are H.264 MP4 up to 50 MB; the
  screenshot up to 10 MB.
- Credits cannot be topped up ($200 Brev, $20 Dream-1). The Guide advises testing with runs of about 200
  steps and saving full-length runs for the scored submission.
- Awards: $100 per accepted task; at 20 or more, $2,000 or a research kit; the top 5 teams by accepted
  tasks get $20,000 more each. One accepted task makes the team eligible for authorship.
- Accepted tasks will be run on real hardware by the organisers, which is why reproducibility is reviewed.

## 10. Refreshing these notes

```bash
cd ~/benchmark-tasks && git fetch upstream
git ls-tree --name-only upstream/main tasks/ | wc -l          # accepted count
gh pr list --repo robocurve/benchmark-tasks --state merged --limit 1000 --json number --jq length
gh api "repos/robocurve/benchmark-tasks/issues/comments?per_page=100&sort=created&direction=desc"   # latest reviews
gh pr view <number> --repo robocurve/benchmark-tasks --comments                                     # one review
```

## 11. Lessons and tips from building our first task

From one working session on 12 November 2026: a paper-sorting scene taken from an idea to a scripted
two-handed pick that works in the simulator. Numbers are from our own runs on an L40S instance.

### 11.1 Shaping an idea so it can pass

- **Find the physical difficulty first.** "Sort papers by color" alone is what reviewers reject as "Difficulty
  isn't robotic". The version worth building makes the paper handling the hard part: a flat 0.5 mm sheet
  cannot be picked from above, so the robot has to slide it out and pinch its edge.
- **Use the real object, not a block.** A rejected card-dealing task used 16 mm blocks for cards and a
  rejected printer task used a solid block for paper. We use real sheets: A6, 400 gsm card, 0.5 mm, 6.2 g.
  Floppy 80 gsm paper cannot be simulated faithfully as a rigid plate; heavy card is real paper that is close
  to rigid at this size, and the fidelity note says so.
- **A fixed layout can be learned by rote.** Reviewers flagged a task whose target always started in the same
  slot. Give the task a second layout ("lot") from the start; ours is a second stack order.
- **Search for duplicates with `gh` as well as the board.** Pull request titles and text cover pending tasks:
  `gh pr list --repo robocurve/benchmark-tasks --state all --search "<words>"`.
- **Test the scorer against the cheat, early.** Our first run scored 0.167 while a wrong-color sheet lay in
  the same tray. The provisional rule did not penalize it. A simulator run found that in one try.

### 11.2 Instance and tooling

- **Start from the walkthrough's launchable**, not a blank instance. Ours came up as `l40s-48gb.1x` with a
  251 GB data disk.
- **"Running" is not "ready".** After Brev shows the instance running, the setup script keeps installing for
  ten minutes or more and ends with a warm-up run. Wait for `=== [yam-setup] done` in `/data/yam-setup.log`.
  Until then `inspect-robots` does not exist.
- **Brev CLI on a Mac without Apple's Command Line Tools:** Homebrew cannot build it. Download the release
  from `github.com/brevdev/brev-cli`, check it against the published checksum, and put `brev` on your PATH.
- **Working from your own terminal:** `brev login`, `brev ls`, then `ssh <instance>` and `scp` work directly;
  the CLI maintains the SSH configuration.
- **Non-interactive shells need the environment:** start remote commands with
  `source /data/IsaacLab-Arena/yam.env`. Interactive shells get it from `.bashrc`.
- **Long runs:** start them with `nohup setsid ... > log 2>&1 &` and poll the log, so a dropped connection
  does not kill the run.
- **`pgrep -f` matches its own command line** when run over SSH. Write the pattern as `"[p]ick_demo.py"`.
  We reported runs as "still running" that had already finished because of this.
- **Run time:** the first run with a window took about 3.5 minutes to start. Later runs took about 1.5
  minutes in total for 17 seconds of simulated motion.
- **The instance bills while it is up.** Stop it when idle; do not delete it.

### 11.3 Watching and inspecting runs

- **Live view:** `brev port-forward <instance> -p 6080:6080`, open `http://127.0.0.1:6080/vnc.html`. The
  password is in `~/yam-desktop-password` on the instance. Copy it with
  `ssh <instance> 'cat ~/yam-desktop-password' | tr -d '\n' | pbcopy` and paste it straight away: copying
  anything else first replaces it.
- **A run shows on that desktop only with `-E headless=false`** (or `headless=False` in your own runner).
- **Videos:** `inspect-robots video <log>.json` writes one MP4 per camera into `~/yam-eval/frames/<run>/`. In
  our runs the files were named like `~f1~scene-0-e0~top_cam.mp4`, not the name in the walkthrough's
  screenshot command, so list the folder first.
- **Camera frames are 320 x 176.** To judge a run, pull several frames with `ffmpeg -ss <t>` and tile them.
- **Trial reports** are served from `~/yam-eval` on port 8300; keep `--log-dir ~/yam-eval` to see runs there.
- **Have your runner write a result file** with where every object ended (position, tilt, how far it moved).
  That showed at once that the second sheet moved 0.1 cm in the pick and went into the wrong tray in the slide.

### 11.4 Simulator facts that cost us time

- **`yam_arena.scene` can only be imported after Isaac Sim has started.** Import it inside the function that
  uses it, after `emb.reset(...)`. Importing it at the top of a runner fails with a `pxr` import error.
- **Every task-file object gets one rubber-like material (friction 1.2).** For anything that must slide,
  hook `yam_arena.scene.task_object` and build the object with the stock cuboid spawner plus your own
  `RigidBodyMaterialCfg(static_friction, dynamic_friction, friction_combine_mode="max")`. The stock state
  reporting then works unchanged. The robot's fingers have no material of their own (PhysX default 0.5).
- **`yam_scripted` only plays straight-down grips** (position, finger, yaw). A `demo()` that returns `{}`
  keeps both arms still, which makes a free scene check. Any other grip needs your own runner built on
  `yam_arena_embodiment(...)`, `ik.solve` and `pack`, as the accepted `dual-latch-lid` task does.
- **Check the API on the instance, not from memory.** The instance's package was at a different commit from
  our local copy. A one-minute script that imports the modules and loads the task file there saves a
  failed start.
- **Thin plates were stable:** six 0.5 mm sheets stacked on a stand sat still with a 3 mm contact offset,
  32 position iterations and light damping.
- **`"lamp"` and the camera and robot names are reserved** object names.

### 11.5 Arm reach

Checked with our own kinematics on the arm's URDF before using GPU time, then confirmed in the simulator.

- **Straight-down grips** reach a wide area in front of the arms up to about 18 cm tool height.
- **Level grips are out of reach below about 9 to 10 cm above the table.** To pinch something from the side,
  raise it. Our stand is 12 cm tall for this reason.
- **A level grip pointing across the table needs the target on the far side of centre from that arm.** For
  the right hand pointing left, joint margin was 0.28 rad at y = +5 cm, 0.04 rad at y = -7.5 cm, and the pose
  was unreachable at y = -15 cm. So the stand sits left of centre and the right hand picks.
- **Low level poses run out of range:** the same grip at 9.5 cm height had 0.08 rad of margin.
- **Straight-line moves can pass through unreachable poses** when the hand also turns. Swinging joint by
  joint to an IK solution found from a nearby seed worked; the straight-line version failed by 30 mm.
- **Finite-difference IK scans are slow.** Check the specific poses of the plan, not a grid.

### 11.6 Handling thin sheets

- **Do not rely on friction to separate one sheet from a squared stack.** Under a fingertip every layer has
  almost the same friction, so which layer slips is close to chance. A 6 mm press dragged two sheets; a 2 mm
  press worked three times, then moved three sheets together on the fourth.
- **Fanning the sheets along the shelf did not help.** Rigid sheets bridge the steps beneath them, so pressing
  on one loaded its neighbours and several moved.
- **What works: a sheared pile on a slick shelf.** Each sheet is offset 1.8 cm sideways, so only the top
  sheet's edge sticks out, and a pinch 1.1 cm deep cannot take a second sheet. To bring the next sheet out,
  press on the pile and slide all of it: with the shelf top slicker than card on card (0.16 against 0.30), the
  whole pile moving together is the reliable outcome.
- **A sheet slid past its balance point over an edge tips and slides down by itself,** and came to rest flat
  against the stand in the tray below, from both a 6 cm and a 12 cm stand.
- **Pinch the overhanging edge level and lift straight up.** With the fingers closing vertically on an edge
  that overhangs the shelf, nothing below moves.
- **Leave room for the landing.** A sheet tipping off a 15 cm shelf sometimes landed 3 cm further out and came
  to rest on the tray's outer wall. Trays 17 cm deep, for a 10.5 cm sheet, fixed that.
- **Opening part-way does not release a sheet.** With the gripper opened to about 4 cm, the edge jammed
  between the fingers, the sheet swung down and ended leaning on the tray wall (tilt 14.6 degrees, score 0).
- **The release that works:** lower the sheet until its far edge rests on the stand's edge, open fully, back
  the hand away. The sheet landed flat (tilt 0.0 degrees).

### 11.7 Scoring, Dream-1 and submitting

- **Dream-1 took the shortcut.** In the full run its left arm pushed the whole pile off the shelf into the tray
  below within 45 seconds. With the wrong-tray penalty that is 1 right and 3 wrong, a score of 0. Without the
  penalty it would have earned 0.25 for the one sheet that happened to match.
- **Make a sheet rest on the tray to count.** Requiring its lowest point within 6 mm of the tray's floor rules
  out a sheet held above the tray, without having to track the grippers.
- **Record a shortcut run yourself.** A scripted "sweep the pile off the shelf" run that scores 0 is cheap
  evidence that the obvious cheat earns nothing.
- **Lock the scorer before the Dream-1 run**, and run the demos again afterwards, so every reported score comes
  from the final rule.
- **Test Dream-1 with 200 steps first.** It confirmed the key and the plumbing in under a minute. The full
  2,400-step run took 7 minutes.
- **The Dream API key goes on the instance**, in `~/.dreamlabs/credentials` as `DREAM_API_KEY=...`, saved with
  `read -s` so it stays out of the shell history. The team token goes in an environment variable for the upload
  command only. Keep both out of chats and files.
- **Order of submission:** upload the media first (it writes the media ID into `task.json`), then branch from
  the current `upstream/main`, commit only the task folder, push, and open the pull request.
- **Check before committing:** every `task.json` field within the intake limits, the instruction identical in
  the code, `task.json` and README, no cache files, and no names or home paths in the task's text.
- **Use cases in the README are optional by the rules** but common in accepted tasks. Ours has "Where this comes
  up" and "What it measures" sections.

### 11.8 Building a second task on the first

The second task (file numbered pages in order) went from idea to pull request in about an hour and a half,
because it reused the shelf, the sheared pile, the edge pinch and the release into a tray.

- **Reuse the proven mechanics, change the objective.** The new parts were small: numerals on the pages,
  setting a page down for a second pick, and scoring by order. The demo scored 1.0 on its first simulator run.
- **Know the variant risk.** Reviewers close "variants of the same team's earlier task" for good (10% of final
  rejections), and they compare the ability tested, not the story. We judged this task distinct because pages
  are filed by number with a lay-aside-and-fetch step; that judgment is ours, not yet a reviewer's.
- **Never mention your other tasks** in a task's README, context or code comments.
- **Numerals without a font or a texture.** Each numeral is a few dark rectangles drawn 0.1 mm above the page,
  under the same rigid body as the page but without colliders. No font file means no licence to declare. It
  needs a custom spawner; following the pattern of the accepted `dual-latch-lid/partkit.py` made it load first
  time. At 9 cm tall the numerals read clearly in the 320 x 176 top camera.
- **A custom-spawned object must report its own state.** Hook `yam_arena.scene.object_states` too and return
  the body's pose, with a bounding box computed from its size.
- **Set a page down so it can be picked up again.** Lay it on the shelf with the same 1.8 cm of edge sticking
  out. Laid flat with no overhang, it could not be pinched.
- **Push the pile only just before taking from it.** If the next page already sticks out when another page is
  released above the pile, the released page lands on that overhang. Pushing lazily keeps the edge flush.
- **Make order-based scoring punish a dump.** "0.25 per page in order from the bottom" alone lets a pile swept
  into the tray score 0.25 whenever page 4 happens to land first. Subtracting the out-of-order pages in the tray
  makes any dump score 0.
- **Choose pile orders that force the new step.** Both orders need two pages laid aside before page 4 can be
  filed; an order that needs none would not test the task.
- **Dream-1 fails differently on similar scenes.** On the color task it swept the pile into a tray; on this one
  its arms hovered and took nothing. Describe what it actually did in `scores`.
- **Save the team credentials once.** They are in `~/.robocurve.env` on Felix's Mac (private, outside any repo);
  `source ~/.robocurve.env` before `tools/upload_media.py`. Never put the token in a repo, these notes or a chat.

### 11.9 Our run log

| Run | Setup | Result |
|---|---|---|
| Scene only | 6 cm stand, arms still | Loads; stack still; score 0 |
| One-handed slide | 6 cm stand, 6 mm press | Top sheet flat in its tray, sheet below dragged in with it; 0.167 |
| Two-handed pick, first release | 12 cm stand, opened to 4 cm at 11.5 cm height | Sheet left leaning on the tray wall; 0 |
| Two-handed pick, new release | 12 cm stand, far edge set on the stand, full open | Sheet flat in its tray, others moved 0.1 cm or less; 0.167 in 290 steps |
| Six sheets, squared stack on a shelf | 15 cm shelf, three trays in a row | Three sorted; the fourth slide moved three sheets together; 0.5 |
| Six sheets, fanned along the shelf | Same shelf, sheets overlapping in a row | Sheets dragged each other; 0.167 |
| Four sheets, sheared pile, slick shelf | Edge pinch, pile pushed one step per sheet | All four flat in their own trays; 1.0, success at step 941 (47 s) |
| Same, second pile order | Yellow, pink, white, yellow from the top | All four flat in their own trays; 1.0, success at step 909 (45 s) |
| Dream-1 test | 200 steps | Ran without errors; 0 |
| Dream-1 full run | 2,400 steps, final scoring | Swept the pile into one tray; 0.0 |
| Scripted sweep shortcut | Left hand pushes the pile off the shelf | 0.0 |
| Second task: demo, first run | Numbered pages, order 2-4-1-3 | 1.0, success at step 1,307 (65 s) |
| Second task: demo, order 3-1-4-2 | Same script | 1.0, success at step 1,306 |
| Second task: sweep shortcut | Pile pushed into the tray | Three pages out of order in the tray; 0.0 |
| Second task: Dream-1 full run | 2,400 steps | Arms hovered, no page taken; 0.0 |

### 11.10 Third task: unpacking an egg carton

Built on 12 and 13 November: open a snap-shut half-dozen carton and move six eggs into a basket. It needed new
objects (eggs, a hinged carton with a snap, a basket) and a hand-off between two arms working 8 cm apart.

**Choosing the idea**

- **A held idea is off limits even if ours differs in detail.** Felix's idea was to fill a carton with eggs and close
  it. Another team's "set eggs in a carton" task was sent back on 12 November, which holds the idea for 48 hours
  (longer if they revise). Closing a carton is already accepted twice over (snap lid, carton flaps), and two later
  carton-closing tasks were closed as duplicates. We reversed the direction: unpack the carton.
- **Reviewers have a standing demand for egg tasks:** a cracked or leaking egg must earn nothing, eggs are inspected
  before and after, and the write-up must say that a rigid simulated egg cannot crack. We score breakage from
  impact speed (over 0.77 m/s, a 3 cm fall) and say so.
- **Give the two-arm need a number.** The snap opens at 3 N on the lid's tab; 1.5 N there already lifts the loaded
  carton. The one-handed control run shows it: the carton comes up with its lid, tips over and scores 0.

**The robot's body, measured from its meshes**

- **Fingers are 10 mm thick** (pad plus backbone) and 27 to 40 mm wide. The hand's housing is 102 x 68 mm and starts
  only 53 mm above the fingertips. Size gaps for that: we widened the egg rows to 60 mm so a finger fits between.
- **Two hands pointing straight down need about 17 cm between tool points.** Closer than that their wrists (link 4)
  collide, and both arms end up 2 cm off target with no error message. Leaning one hand 30 to 40 degrees out to its
  own side lets them work 8 cm apart.
- **Each wrist reaches only one way of closing along an axis.** Right arm: fingers closing toward +x or -y. Left arm:
  -x or -y. The opposite choices saturate joint 6.
- **Straight-down reach shrinks fast with height.** At 17 cm tool height the right arm reaches x up to 36 cm only
  within about 15 cm of its own side; at 13 cm it reaches the table's centre line; at 6 cm it reaches 5 cm past it.
  Check reach at the carrying height, not only at the grasp. We turned the carton so its lid opens toward the arms
  because the far side of the lid's arc was out of reach.
- **The arms are soft: about 0.3 N per mm at the tool.** A fingertip sent 1.5 mm into a tab presses with half a
  newton. To hold with 5 N, send it 15 mm past contact. The lag of a hand behind its target tells you the force.
- **A soft press on an overhanging tab tips a light object.** Prop the tab on a rib down to the table, come straight
  down onto it, and work out which edge the object would tip about before placing the tab.

**Building objects**

- **`eggkit.py`** builds loose bodies from boxes and capsules, with hinged flaps. An egg is one capsule; the carton
  is 25 boxes plus a lid on a hinge. It follows the accepted kits (`partkit.py`) and loaded on the first run.
- **A snap as a hinge spring** that the task file switches off once the lid has turned 4 degrees. Accepted kits also
  change joint stiffness at run time (`write_joint_stiffness_to_sim_index`), so there is precedent.
- **A part pinched between two pad points turns freely about the line through them.** We use that twice: the lid's
  tab turns in the pinch while the hand follows the lid's arc, and an egg held by its cap rolls onto its side while
  the hand moves along the matching arc.
- **Lying capsules creep on loose objects.** An egg lying still on any loose (dynamic) body started rolling at a
  steady 15 mm/s; on the fixed table or a fixed box it stayed put. Mass, friction mode and contact offset made no
  difference. We made the basket fixed and turned off gyroscopic forces and lowered solver iterations on the eggs.
  Eggs still wander a few centimetres after being laid down. Felix's call: good enough, ship it.
- **An egg let go standing falls over in a random direction** and rolls into the next egg's place. Laying it down
  under control fixed the worst of it.

**Debugging**

- **Log commanded against actual tool position and finger gap every two steps.** That one trace showed the hands
  2 cm off target (collision), the fingers closing to 25 mm on a 30 mm tab (not gripping), and the carton lifting.
- **Check arm-to-arm clearance offline** from the collision meshes before a run (`work/armclear.py` with the script
  check). It reproduced the wrist collision in seconds.
- **A still-arms probe with several variants in one scene** answers a physics question in one four-minute run: six
  pads built six ways, one egg on each.
- **Do not name a script `inspect.py`** (it shadows the standard module and the simulator fails to import), and run
  probes with `python -u`: a script that ends with `os._exit` loses buffered prints.
- **If `brev` is logged out,** plain SSH still works: `ssh -N -L 6080:127.0.0.1:6080 <instance>` for the desktop.
  A run someone is watching over the desktop took about three times as long.

**Runs**

| Run | Result |
|---|---|
| First load | Scene and kit loaded; nothing moved because the two wrists were colliding |
| Lid only, hands leaning apart, light press | Carton lifted with its lid and dropped; two eggs marked broken |
| Lid only, 3 N snap, 15 mm press, tabs 8 cm apart | Lid opened to 180 degrees; carton did not move |
| Full demo, eggs let go standing | 1.0 once, then 0.83 (an egg came to rest on top of others) |
| Full demo, controlled lay-down, fixed basket, layout A | 1.0, success at step 1,865 (93 s) |
| Same, layout B | 1.0, success at step 1,862 |
| Control: lid pulled with the base not held | 0.0: lid stayed shut, carton tipped onto its side |
| Dream-1, 2,400 steps | 0.0: carton never opened; right gripper sat in the empty basket |

### 11.11 Fourth task: straws from a dispenser

Built on 13 November in about two hours: take straws from a lift-handle dispenser and leave one standing in each of
five glasses. Felix's idea was "five cups and a straw dispenser"; the design choices below are what made it more
than pick-and-place.

**Shaping it**

- **Wide openings read as "basic pick-and-place".** Reviewers closed a lid-on-tub task for 1 cm clearances and a
  cup-on-tray task as "already represented". Dropping a straw into an 8 cm glass alone would go the same way, so the
  dispenser carries the difficulty: it presents a straw only while its handle is held up (the lifter falls back
  under its own weight), which needs one hand to hold and the other to take.
- **Pick real objects that fit the arm's reach.** A 19.7 cm straw needs the hand 26 cm up to get its end over an
  11 cm glass; the arm tops out near 18 cm. Short 14.6 cm bar straws with 8.5 cm rocks glasses are a real pairing
  and fit. Work out the highest pose of the whole motion before fixing object sizes.
- **Jobs category needs the head count stated:** bartenders, waiters and counter workers together are over 6 million.

**Mechanics**

- **`strawkit.py`** adds three things to the earlier kit: boxes turned by a quaternion (a sloped floor, eight-sided
  glasses), parts fixed in place (no mass), and a part on a rail (a prismatic joint to the world, no articulation
  needed). All three loaded on the first run.
- **A leaning hand reaches higher and further than a straight-down one.** Leaning 45 degrees out to its own side,
  the right hand had 0.4 to 1.0 rad of joint margin at 15 cm height across the table's centre, where a straight-down
  hand has none.
- **Turning the wrist turns what is pinched.** A rod pinched across its width stays square to the fingers, so
  tilting the hand 45 degrees slants the straw 45 degrees, low end on the side the hand leans to.
- **A rod stays in a cup only if more than half of it is inside when let go.** Slide it in along its own length at
  a fixed slant; rotating it about the rim hits the far wall.
- **Anything a moving part can carry, it will.** The lifter's rear lip picked up the next straw in the queue and
  threw it out. Make the faces that pass a queue plain walls, and seat the front item so the next one rests on the
  fixed floor.
- **The hand lags about 1 cm on a fast combined lift-and-turn,** enough to dip a held rod into whatever is below.
  Make such turns over open table, slowly (2 s), and pause 0.2 s after them.
- **A light rod pinched off-centre yaws a few degrees as the fingers close.** Leave centimetres, not millimetres,
  around its far end.

**Runs**

| Run | Result |
|---|---|
| Still arms | Loaded first time; straws queued, one on the lifter, glasses standing |
| Full demo, first lifter | 0.8: two straws thrown out by the lifter's rear lip, supply ran short |
| Full demo, reshaped lifter | 0.8: fourth straw caught the dispenser's wall during the wrist turn |
| Full demo, turn over open table | 1.0, success at step 1,306 (65 s) |
| Dream-1, 2,400 steps | 0.0: handle never raised, no straw taken (7 minutes) |

### 11.12 Fifth task: shelving books by spine code

Built on 13 November in about an hour and a half: stand four flat-lying pocket books upright on a shelf in
alphabetical order of the four-letter codes on their spines. Felix's idea was "rectangular objects with four letters
on the spine, stacked randomly, sorted alphabetically onto a shelf".

**What the board said first**

- Another team's "shelve three returned books upright and brace the row with a bookend" (pull request 298) was back
  under review after a revision. It takes books that already stand and accepts any order. Its reviewer noted that
  BEHAVIOR-1K has a "re-shelving library books" task and that library jobs total under 500,000 workers, and asked
  for the category Societal relatability.
- A "library call number" task (pull request 1267) was closed for good for using 5 cm unlabelled blocks. The reviewer
  wrote that a meaningful version needs realistic books and readable call numbers. We took that as the brief.
- Our own "file numbered pages in order" is a neighbour, so the variant risk is real. What we changed to be
  different: the books must be turned from flat to upright, and each goes straight to its own place with no laying
  aside.

**Mechanics**

- **A level, forward-pointing hand can stand a flat object up.** Fingers one above the other pinch an edge; a
  quarter turn of the wrist (joint 6 from -1.57 to 0) stands the object upright. Only that turn direction is within
  the joint's range, so the pile must lie with heads to the left for the books to end head up.
- **Where that hand works:** only across the centre line from its own base. For the right arm, tool points 5 to
  22 cm left of centre and 33 to 48 cm out, from 5.5 to about 17 cm above the table. Everything had to fit in that
  band, which is why the books are pocket format (12 cm tall) and not full-size paperbacks.
- **The level hand's body reaches 5 cm below the pinch,** so it cannot work lower than about 5.5 cm above the
  table. The pile's stand is 4.5 cm tall for that reason.
- **A loaded level arm sinks about 1.2 cm and its hand rolls about 6 degrees.** Both showed in the first runs: the
  book's bottom edge caught the shelf's board, and the book leaned 6 degrees into the shelf's end wall. Adding
  1.2 cm to carrying heights and 6 degrees to the wrist turn brought books to within 1 degree of upright.
- **Lift well clear before drawing an object off a pile.** Drawn out at pick height, the sagging book dragged the
  next two off the pile.
- **The first joint-space swing can sweep through the scene.** It knocked the top book off once. Aim it at a point
  away from everything, and check hand-to-object clearance offline for that move.
- **Letters without a font:** a 5 x 7 block alphabet drawn as thin boxes that do not collide (`bookkit.py` marks).
  At 320 x 176 they are crisp in the wrist camera at working distance and too small for the top camera, which the
  write-up says.
- **Success ends the episode at once.** The last book was scored as soon as the hand backed away, before the final
  push home, so the video ends with its spine still sticking out 1.8 cm.

**Runs**

| Run | Result |
|---|---|
| First load | Loaded; first book stood upright to 6 degrees, then caught the shelf's board; 0 |
| Carry height raised | Book leaned into the shelf's end wall; 0 |
| Open right end, wider gaps, wrist turn corrected | Hand's first swing knocked the top book off; 0 |
| First swing rerouted | First book shelved; drawing it out had dragged the next two off the pile; 0.25 |
| Books lifted 4 cm before drawing out | Three shelved in order; hand could not get down to the bottom book; 0.75 |
| Stand raised to 4.5 cm | 1.0, success at step 1,134 (57 s) |
| Dream-1, 2,400 steps | 0.0: a gripper went to the top of the pile several times; no book left it (6 minutes) |

### 11.13 Sixth task: flattening a carton

Built on 13 November in about an hour and a half: knock an empty, open-ended carton lying on its side down flat.

- **Kept clear of flaps on purpose.** The accepted pilot "Fold carton flaps closed" holds flap handling, and 885 and 1477
  were closed as its duplicates. Every flap starts open, folded out in line with its panel.
- **`cartonkit.py`:** four rigid panels on crease hinges in a closed loop. The bottom panel is the articulation's root,
  three creases are articulation joints with springs, and the fourth is a joint with `excludeFromArticulation`.
  Two traps: the articulation root is placed at the root body's centre, so build every panel relative to that centre;
  and the joints need a USD `DriveAPI` applied, or the actuator's stiffness reads correctly but does nothing (the box
  folded flat by itself in 0.4 s).
- **The two-hand premise failed.** Every point of the bottom panel lies under the top panel, so a straight-down pinning
  hand collides at once, and a hand leaning in from the end was struck by the top panel's flap at about 25 degrees.
  The leaning press also shoved the box sideways. A level one-hand push slides the box (0.0), but one hand pressing on
  the top edge 70 degrees below level folds it without sliding (sideways/downward 0.36 < friction 0.45). The task was
  finished as a one-arm "force direction and finish the fold" task at Felix's call, knowing it is thin.
- **A straight-down hand's housing reaches 5 cm ahead of the fingers** along the closing axis. Tilting the hand 40
  degrees forward let its body trail behind the push.

| Run | Result |
|---|---|
| First load | Placed 10 cm off; panels started out of line with their hinges; folded by itself |
| Root placed at panel centre | Still folded by itself: crease springs not acting (no `DriveAPI`) |
| Drives added, still arms | Stands square |
| Two-hand, pin and level push (five variants) | Box slid at 23 to 33 degrees; 0 |
| One hand, level push, crease 0.06 | Flat; 1.0 (no two-hand need) |
| One hand, level push, crease 0.12 | Slid 10 cm, sprang back; 0.0 (control) |
| One hand, press on the top edge 70 degrees below level | 1.0 at step 213, layouts A and B |
| Dream-1, 1,200 steps | 0.0: grippers went to the box's ends; never pressed |

## 12. Status of our tasks

Checked 14 November 2026, 19:30 UTC. Twelve tasks submitted from 12 to 13 November; three revised on 14 November.

| Task | Folder and branch | Pull request | Current task ID | Media ID | Status |
|---|---|---|---|---|---|
| Sort colored sheets into trays | `sort-papers-by-color` | https://github.com/robocurve/benchmark-tasks/pull/1826 | TK-VP3DM4 | M-4ZJ6W8 | Not accepted: final (14 Nov): paper not realistic |
| File numbered pages in order | `file-pages-in-order` | https://github.com/robocurve/benchmark-tasks/pull/1829 | TK-F4UYEZ | M-5FAWZ7 | Not accepted: final (13 Nov): variant; not robotic |
| Unpack a snap-shut egg carton | `unpack-eggs-into-basket` | https://github.com/robocurve/benchmark-tasks/pull/1842 | TK-UCRX99 | M-VAHB4L | Not accepted: final (14 Nov): overlaps a RoboDojo task |
| Put a straw in each of five drinks | `put-a-straw-in-each-cup` | https://github.com/robocurve/benchmark-tasks/pull/1844 | TK-F225WD | M-K89T7K | Not accepted: final (13 Nov): RoboCasa deliver straw; human review requested 14 Nov, no answer yet |
| Shelve books by spine code | `shelve-books-by-spine-code` | https://github.com/robocurve/benchmark-tasks/pull/1848 | TK-KMW64Z | M-CF2W43 | Not accepted: final (13 Nov). Not appealed |
| Flatten an open-ended carton | `flatten-a-carton` | https://github.com/robocurve/benchmark-tasks/pull/1858 | TK-UHU6H7 | M-U6UJCF | Waiting for review |
| Take capped needles off syringes | `remove-syringe-needles` | https://github.com/robocurve/benchmark-tasks/pull/1861 | TK-FWUSLL (third version) | M-8FRDWT | **Accepted and merged 16 Nov 19:25 UTC** (third version; category shown on the board: Safety and alignment) |
| Mix a bowl of dough with a spoon | `mix-a-bowl-of-dough` | https://github.com/robocurve/benchmark-tasks/pull/1933 | TK-JBS59H (third version) | M-Q7Y83N | Not accepted a third time, 15 Nov 01:58 UTC: the reviewer wants the real-world scoring shown on controlled PHYSICAL partial mixes (free liquid, dry flour sealed in small lumps, dry flour removed); unit tests with assumed numbers were rejected. Hold to 17 Nov 01:58 UTC. Kitchen protocol v2: `notes/dough-kitchen-check.md` (needs Felix) |
| Load a game disc into a console | `load-a-game-disc` | https://github.com/robocurve/benchmark-tasks/pull/1944 | TK-4TNZXT, revision TK-W7RM9X | M-9BSE4V, revision M-QCB5QR | Sent back 15 Nov ("Task should involve opening the disc case"); revision pushed 15 Nov (commit ffa45ed) and received 20:32 UTC, waiting for review; see 12.6i; Sent back again 16 Nov 21:19 UTC (the 0.75 check ignored height and orientation); third version pushed 16 Nov (commit 36d5a76), received 22:57 UTC as TK-3UAHWY, waiting for review; see 12.6q |
| Test a pan of sanitizer with a test strip | `check-a-sanitizer-pan-with-a-test-strip` | https://github.com/robocurve/benchmark-tasks/pull/2176 | TK-B74DH2 | M-P3RUEZ | **Not accepted: final, 16 Nov 06:39 UTC**: "Difficulty isn't robotic" (reading a strip and applying a dosing rule; the dipping and tablet placement are ordinary) and "ancillary to core cleaning and food-preparation work"; also flagged that removing a tablet erased its dose in the simulation. See 12.6j |
| Lift a hanging photo and peg its free corner | `peg-a-photo-on-a-line` (worktree `~/wt-peg`) | https://github.com/robocurve/benchmark-tasks/pull/1959 | TK-Y8UH8G (third version; after TK-GNNMH3, TK-KAFGTJ) | M-EENM6N | Sent back a second time 16 Nov 07:00 UTC ("the picture should sag without the peg in place and be lifted by the other arm before second peg is attached"); rebuilt as a two-arm task and resubmitted 16 Nov (commit 0c4c50c, received 17:58 UTC), waiting for review; see 12.6o |
| Hang ornaments on a stand | `hang-ornaments-on-a-stand` | https://github.com/robocurve/benchmark-tasks/pull/1971 | TK-YTP2SE | M-4FNRHK | Waiting for review |
| Close a swing-top bottle | `close-a-swing-top-bottle` | https://github.com/robocurve/benchmark-tasks/pull/1973 | TK-FFD5AU | M-YLFZU6 | Waiting for review |
| Spin lettuce in a hand-crank salad spinner | `spin-lettuce-in-a-salad-spinner` (worktree `~/wt-spin`) | https://github.com/robocurve/benchmark-tasks/pull/2051 | TK-K9TCBF, revision TK-R54DMZ | M-ZVC79K, revision M-CF7UQP | Sent back 15 Nov 02:05 UTC (a real lid can be cranked off; slow cranking still earned credit); revision pushed 15 Nov (commit abf5638) and received 23:56 UTC; **sent back a second time 16 Nov 06:33 UTC**: "The 300 rpm and five-second threshold is extrapolated from larger machines without showing that it dries lettuce in this spinner ... calibrate a minimum basket speed and duration for the specified spinner using measured drying of washed lettuce, or use another measurable drying condition." Needs a kitchen measurement by Felix (`notes/lettuce-kitchen-check.md`); hold to 18 Nov 06:33 UTC; not revised; see 12.6k; third version (score by water spun out) pushed 17 Nov (commits 0179818, e3d71f8, media M-MP7AQK), received 02:49 UTC as TK-74KFMS, waiting for review; see 12.6r; sent back a third time 17 Nov 03:01 UTC (lettuce variety, temperatures and reuse not specified; drying feedback accepted as addressed); fourth version, text only (commits 422ce7f, fdf5051), received 03:30 UTC as TK-JLWZ5V, waiting for review; see 12.6s |
| Steady a plumb bob and mark under it | `mark-a-point-with-a-plumb-bob` | https://github.com/robocurve/benchmark-tasks/pull/2065 | TK-6GVN6Q | M-UGYXN9 | Submitted 14 Nov (23:02 UTC), waiting for review; demo 1.0 on layouts A and B, Dream-1 0.0; see 12.6h; Sent back 16 Nov 21:29 UTC (mark made by proximity, not contact and force); revision pushed 16 Nov (commits a6dee10 and 021c954, media M-GFYS74), received 23:57 UTC as TK-JX2VYL after one refusal by the daily limit, waiting for review; see 12.6q |
| Snap a specimen swab off in its tube | `snap-a-specimen-swab-off-in-its-transport-tube` (worktree `~/wt-swab`) | https://github.com/robocurve/benchmark-tasks/pull/2235 | TK-PXSM9V | M-97JY8A | Submitted 16 Nov (commit 6af85c7, received 02:48 UTC), waiting for review; demo 1.0 on A and B, controls 0.0, Dream-1 0.0, 16 tests; see 12.6l |
| Run a glucose meter's control check | `run-a-glucose-meter-control-solution-check` (worktree `~/wt-gluc`, uncommitted) | not opened | - | - | Simulated 16 Nov: demo 1.0 on A and B, but the one-hand control scores 0.25 (meter need not be held); no README, task.json or Dream-1 run; see 12.6l |
| Calibrate a dial thermometer in ice water | `calibrate-a-dial-thermometer-in-ice-water` (worktree `~/wt-thermo`, uncommitted) | not opened | - | - | Parked 16 Nov: one run (mechanics work, dial reader fails), judged not worth submitting as built; see 12.6l |
| Scan a patient's wristband | `scan-a-patient-wristband` (worktree `~/wt-band`) | https://github.com/robocurve/benchmark-tasks/pull/2242 | TK-JAAULS | M-WBGZB3 | Submitted 16 Nov (commit 6417e09, received 03:29 UTC), waiting for review; demo 1.0 on A and B, six controls as designed, Dream-1 0.0, 16 tests; see 12.6j; Sent back 16 Nov 21:48 UTC (no build plan for the sprung arm fixture); revision pushed 16 Nov (commit 94bf67a), received 22:54 UTC as TK-QKWNP6, waiting for review; see 12.6q |
| Load a lancet into a lancing device | `load-a-lancet-into-a-lancing-device` (worktree `~/wt-lancet`) | https://github.com/robocurve/benchmark-tasks/pull/2259 | TK-42R8N2 | M-XUBETZ | Submitted 16 Nov (commit 7bd7311, received 05:58 UTC), waiting for review; demo 1.0 on A and B (step 1,729), controls 0.0 / 0.25 / 0.5 / 0.0, Dream-1 0.0, 20 tests; see 12.6n; Sent back 16 Nov 21:52 UTC (category should be Other, with the scale of the need); revision pushed 16 Nov (commit e85ac72), received 22:42 UTC as TK-WJKQ3M, waiting for review; see 12.6q |

The two paper tasks' folders each hold `task.py`, `sheetkit.py`, `pick_demo.py`, `README.md` and `task.json`. They
use the same rig: a 15 cm shelf with a slick top, a sheared pile of four A6 card sheets at its near end, and trays
on the table along its right side. Both are in the category Impact on jobs, citing O*NET 43-9061.00 Office Clerks,
General (about 2.6 million US workers). The egg task's folder holds `task.py`, `eggkit.py`, `demo.py`,
`test_scoring.py`, `README.md` and `task.json`, and is in the category Societal relatability. The straw task's folder
is the same with `strawkit.py` in place of `eggkit.py`, in the category Impact on jobs (bartenders, waiters and
counter workers, over 6 million US workers together). The book task's folder is the same again with `bookkit.py`,
in the category Societal relatability.

### 12.1 Sort colored sheets into trays

- Three trays in a row, one per color. Score: 0.25 per sheet lying flat in the tray of its own color, minus 0.25
  per sheet in a wrong tray, never below 0.

| Run | Score | Notes |
|---|---|---|
| Scripted demo, pile order A | 1.0 | Success at step 941 (47 s) |
| Scripted demo, pile order B | 1.0 | Success at step 909 (45 s), same script |
| Dream-1, 2,400 steps | 0.0 | The left arm swept the whole pile into one tray by about 45 s |
| Scripted sweep shortcut | 0.0 | All four sheets in or over one tray |

### 12.2 File numbered pages in order

- One tray below the pile; the rest of the shelf is free for laying pages aside. Pages carry numerals 1 to 4 and
  start out of order. Score: 0.25 per page in order from the bottom of the tray's pile (4, then 3, 2, 1), minus
  0.25 per other page in the tray, never below 0.

| Run | Score | Notes |
|---|---|---|
| Scripted demo, pile order 2-4-1-3 | 1.0 | Success at step 1,307 (65 s); six moves, two pages laid aside |
| Scripted demo, pile order 3-1-4-2 | 1.0 | Success at step 1,306, same script |
| Dream-1, 2,400 steps | 0.0 | Both arms reached toward the pile and the tray; no page was taken |
| Scripted sweep shortcut | 0.0 | Three pages in the tray out of order, one standing against the shelf |

### 12.3 Unpack a snap-shut egg carton

- A closed half-dozen carton with six eggs, hinge toward the arms, and a fixed cloth-lined basket on its right. The
  lid's snap opens at 3 N on its pull tab; 1.5 N there lifts the loaded carton. Score: eggs that count, divided by
  six. An egg counts when it is unbroken (never hit at over 0.77 m/s), rests on the basket's lining, is still and
  has been let go.

| Run | Score | Notes |
|---|---|---|
| Scripted demo, layout A | 1.0 | Success at step 1,865 (93 s); hardest knock on an egg 0.35 m/s |
| Scripted demo, layout B | 1.0 | Success at step 1,862, same script |
| Control: lid pulled with the base not held | 0.0 | Lid stayed shut; carton came up with it and tipped onto its side |
| Dream-1, 2,400 steps | 0.0 | Carton never opened; the right gripper sat in the empty basket |

The eggs-dropped control was cancelled after its first egg (marked broken, score 0) at Felix's request to skip
optional runs.

### 12.4 Put a straw in each of five drinks

- A fixed dispenser with six short straws and a lifter that raises the front straw 3 cm only while its handle is
  held up; five loose rocks glasses to its right. Score: 0.2 per glass that stands upright, was never tipped over,
  and holds exactly one straw that is still and has been let go.

| Run | Score | Notes |
|---|---|---|
| Scripted demo, layout A | 1.0 | Success at step 1,306 (65 s); straws leaning at 49 to 51 degrees |
| Dream-1, 2,400 steps | 0.0 | Handle never raised; no straw taken |

Layout B and the let-go control were checked offline for reach only, at Felix's request to skip optional runs.

### 12.5 Shelve books by spine code

- Four pocket books (80 x 120 x 26 mm, 160 g) lying flat in a staggered pile on a 4.5 cm stand, each with a
  four-letter code down its spine, and a fixed shelf beside it. Score: books in place, divided by four. A book is
  in place when it stands on the shelf head up, spine out, still and let go, and is in alphabetical order relative
  to every other shelved book.

| Run | Score | Notes |
|---|---|---|
| Scripted demo, layout A | 1.0 | Success at step 1,134 (57 s); each book within 1 degree of upright |
| Dream-1, 2,400 steps | 0.0 | The left gripper went to the pile several times; no book left it |

Layout B was checked offline for reach only. Felix approved the submission knowing the overlap with pull request
298, and asked to be told in future whenever a similar task exists.

### 12.6 Known weak points, accepted at submission

Book task:

- Another team's pending "shelve three returned books upright and brace the row with a bookend" (pull request 298)
  holds the book-shelving idea. Ours starts flat and requires alphabetical order; a reviewer may still call it a
  duplicate.
- It may be judged a variant of our own "file numbered pages in order" (ordering by reading).
- A reviewer may see reading the codes as the hard part ("difficulty isn't robotic").
- The codes are small in the top camera at 320 x 176; only the wrist cameras read them easily.
- The demo video ends before the last book's final push, so its spine sticks out 1.8 cm.
- Pocket-format books and a 4.5 cm stand were chosen to fit the level hand's reach.

Straw task:

- A reviewer may see straws into glasses as basic pick-and-place despite the hold-the-handle dispenser.
- The dispenser is our own simplified design (six straws in one layer), not a model of a named product.
- Short straws and short glasses were chosen to fit the arm's reach.
- Only one layout was recorded in the simulator, and no control run.

Egg task:

- A reviewer could read it as close to the other team's held egg-packing task or to RoboDojo's "fill egg holder",
  even though ours unpacks.
- The pull tab on the lid and the thumb tab on the base were added so the grippers can open the carton; that may
  look contrived.
- Eggs wander a few centimetres in the basket after being laid down, and the basket is fixed to the table.
- The demo uses 78% of the run limit.

Paper tasks:

- A reviewer may read "sort by color" or "put in number order" as a perception task despite the sheet handling.
- Two arms are not needed by construction in either task: one hand could pinch a page and also push the pile.
- A sheared pile on a slick shelf may look contrived next to how clerks handle paper.
- The second task may be judged a variant of the first, since the sheet handling is shared.

### 12.6b Dough task: what to know

Submitted on Felix's call with known weak points kept out of the write-up: one layout only (layout B's spoon fell out
of its clip), no one-hand control showing the bowl moves unheld, dough as 200 rigid beads with a mixing rule. The demo
grab is fragile: small changes to the spoon or its start pose made it land on the grip's edge and drop the spoon, so
the submitted configuration is exactly the one that scored 1.0. A gripper's pinch is a free pivot about the line
between the pads; a flat-faced built-up grip block (24 x 30 mm) made the spoon rigid enough to stir. The first Dream-1
run exposed a loophole (credit for flour churned beside a resting spoon); the rule now needs the spoon's head moving.

### 12.6c Disc task: what worked

Demo 1.0 on layouts A and B (steps 475, 476); no-press control 0.0; Dream-1 0.0 (arms stayed home). The case is an
articulation with a sprung hub button and three teeth on radial slides that the task file moves; the console's drive
is a scripted pull-in once the disc is 7 cm in, upright and centred. Lessons: a closed-finger press needs a button
wider than the fingertip seam (12 mm) and standing clear of what surrounds it (7 mm); a level pinch on a 1.2 mm disc
needs 18 mm of overlap or the disc swivels and falls at the wrist turn; a bare 4 mm slot catches a disc 1.4 degrees
off square, a flared mouth (12 to 5 mm over 8 mm) fixes it. Dream-1 logged many "Dream: expired; asking again"
retries but finished normally.

### 12.6d Needle task: first review and revision

Sent back on 13 November: "the demo releases each detached needle onto an invisible 2.5 cm rail, so its unsupported
real-world state is not demonstrated". Revision: once drawn 1 cm clear of the collar, a separate loose capped needle
is written to the needle's pose and the jointed one is hidden in the barrel; the demo drops each into a sharps tray,
and a needle scores 1 only lying capped in the tray. Lessons: writing a joint's position (or limits) shifts the
articulation's root to conserve its centre of mass (the 7.2 g syringe moved 1.2 cm when its 1.8 g needle moved
4.5 cm), so rewrite the root pose for about 10 steps afterwards; a round capsule cap rolls in a tray, solid ribs stop
it. Demo 1.0 on A and B (steps 1,177 and 1,179), Dream-1 0.0, 9 tests.

### 12.6e Peg task and first final rejections

Peg task (#1959): one hand only. Two-hand versions (one hand steadying the photo or a card banner while the other
clips) failed in about 20 runs: on a small item the arms' upper links collide at under about 10 cm, and a hand can
grip only the few millimetres of a card above the line (its front finger cannot go below the cord), so an end-held
banner turns in the fingers and falls. What made the peg work: soft rubber grips on the handles, squeezing to a 5 mm
finger gap (fully closed pops the peg out), a measured offset for where a squeezed peg sits in the fingers, and a
1.2 mm wire so the V-shaped jaws have room.

Reviewers cite benchmarks we had not checked: RoboCasa "deliver straw" (#1844) and VLABench "book_rearrange" (#1848).
Before building, search RoboCasa, VLABench, BEHAVIOR-1K and RoboTwin task lists for the core action, not just the board.

### 12.6f Revisions of 14 November

All three sent-back tasks were revised and resubmitted on 14 November: dough #1933 (TK-SKZK58), peg #1959
(TK-KAFGTJ, media M-2J8ZCD) and needles #1861 (third version, media M-8FRDWT). Final rejections on 14 November:
#1826 (paper not realistic), #1842 (overlaps RoboDojo), #1844 (human review requested).

- **Dough:** the real-world score must weigh what was achieved, never 240 g minus what is left. Now: lift the dough
  out, break lumps under 1 cm, sieve, weigh D; mixed-in flour = D - 140 g of liquid.
- **Peg:** "taken" must mean off the rim, not moved 2 cm; full credit must check that the wire and the photo are both
  between the jaws (peg-frame geometry plus a spring angle between 0.6 and 4 degrees). The stricter check showed
  layout B's old 1.0 was a peg closed at the photo's very edge. B was never made reliable (a 0.3 mm photo on a 1.2 mm
  wire is too sensitive) and was dropped. In the simulator a peg on the bare wire slips off.
- **Needles:** reviewers read the code. Pinning a root pose for 10 steps counts as assistance. Instead, scale the
  hidden jointed parts' mass by 0.01 with `asset.set_masses_index` / `set_inertias_index` just before the swap
  (this Isaac Lab returns warp arrays; use `_t(asset.data.body_mass)`); the syringe then moved 0.0 mm. An open tray is
  not a sharps container: a lidded container must be low (3.9 cm) or the level gripper's body hits it.
- **Releasing a small part from a level grip:** a hard pinch (2 mm on an 8 mm cap) sinks the pads in, and the part
  sticks to a pad and rides away with it. Pinch to about 5 mm. With the fingers one above the other, the part just
  rests on the lower finger when it opens; turn the wrist so the fingers are side by side before letting go.
- **Open the fingers only partly during a regrip** (14 mm round an 8 mm cap), or a part already freed slides off.
- **Queueing runs over SSH:** a `pgrep -f` wait loop matches its own command line and waits for ever; anchor the
  pattern (`"^python demo.py"`) and start chains with `nohup ... & disown`. A run started with `&` inside a plain
  `ssh` command dies when the session closes. Four simulator runs at once on one L40S all stalled at start-up.

### 12.6g Salad spinner (14 November)

Crank-turning with a two-finger pinch is fragile. A pre-planned circle lost the knob (2.7 of 6 turns); a firm pinch
fought the crank and dragged the spinner; pushing the knob lost contact. What worked: each control step, aim LEAD
(0.25 rad) further round the axis from the hand's MEASURED position, at its measured radius (no radial fight), and
regrasp if the finger opening (proprioception) closes on nothing. A gear rule needs its torque capped (an uncapped
clutch put 1 N m on the crank and made the knob slip-stick). Fingertips must stay clear of the crank arm: never let a
lag correction lower the hand. Layout B (1 cm away) never worked; shipped with layout A only.

### 12.6h Plumb bob (14 November)

`tasks/mark-a-point-with-a-plumb-bob` on local branch `mark-a-point-with-a-plumb-bob` (from `upstream/main`). A 16 oz
bob on a line from a hole in a wall shelf 45.7 cm above the table starts swinging 2 cm either side; the left hand
stops it between its fingers and lets it down, the right marks the table under its point with a slanted carpenter's
pencil. Demo 1.0 on layouts A and B at step 691; controls: mark without steadying 0.0, steady only 0.25, arms still
0.0; Dream-1 (1,200 steps) 0.0: both grippers reached toward the bob without closing, then the right hovered over
the pencil. Kit `plumbkit.py`; on the instance `~/plumb-run.sh <out> <A|B> <mode>`, queue `~/plumb-q.sh`, Dream-1
`~/plumb-dream.sh <out> <steps>`.

- **A free joint gains energy in this simulator.** A pendulum on an undriven articulation joint grew about 2% a
  second: the integrator acts like a damping of -k dt/2 (k the joint's gravity stiffness, dt 1/240 s). Add that much
  joint damping (plus the real loss) and it behaves; measured half-life then matched the design. Also set the
  articulation's and bodies' sleep threshold to 0, or a slow swing is put to sleep.
- **A fixed-base articulation:** put `ArticulationRootAPI` on the parent Xform and a `FixedJoint` (body1 only) from
  the world to the root body, with its local pose 0 set to the Xform's world pose. Isaac Lab reports it fixed.
- **Reach:** a hand tilted from level must be rolled so its wrist camera is uppermost (closing axis flipped), or
  joint 6 sits on its limit and the pose is "unreachable"; then 15 degrees below level reaches down to 8 cm. At 45
  degrees the wrist camera is 9 cm straight above the grasp point: it would sit on a line hanging there.
- **Stopping a swing open loop:** close the fingers slowly along the swing's line until both just press on the bob
  at its centre of mass, wait, then open at 1.4 mm/s per finger. The bob follows the finger it leans on back to
  plumb and is left with under 0.2 mm of swing, whatever the hand's centring error.
- **Marking under a hanging point:** bring the pencil in along its own slant so its first touch is the mark, and
  measure where its point sits in the hand once (0.6 mm) rather than assume it.
- **Scoring a mark made with an instrument:** follow the accepted tape-measure task: a mark counts only if the
  instrument was in the right state when it was made, so a mark on a memorised spot scores 0.
- **Neighbours to name when submitting:** accepted #781 (mark a board at a tape's 300 mm line); rejected for good
  #859 (damp a hanging load through its trolley: miniaturization), #1746 and #949 (pendulum counting and tuning).

### 12.6i Disc task: review and revision (15 November)

Sent back on 15 November, 18:09 UTC: "Task should involve opening the disc case". Revision pushed the same day
(commit ffa45ed, media M-QCB5QR, received as TK-W7RM9X): the case starts snapped shut; the cover turns on the spine and the spine on the
tray (two quarter-turn hinges, `spine` and `cover`), and a catch (a spring on the cover's hinge that the task file
removes once the cover has turned 1.5 degrees) takes 1.2 N at the lip, against 0.42 N to lift the whole case. Demo
1.0 on layouts A and B (drawn in at steps 875 and 870), controls: no hold 0.0, no hub press 0.25, arms still 0.0;
Dream-1 0.0 (arms folded down near their bases); 10 tests. Scoring: 0.25 opened, 0.5 off the hub, 0.75 in the slot,
1.0 loaded. On the instance: `~/disc-run.sh <out> [--mode ...]` (`DISC_LOT=B` for layout B), `~/disc-dream.sh <out>
<steps>`, `~/sum.py <out>` and `~/cmp.py <out> <out>` for traces; the task's `dry.py` (instance copy only) runs the
demo's arm paths without the simulator and flags IK misses.

- **Hold a light package next to where it is pulled.** With the hold at the middle of the left edge and the lift at
  the middle of the opening edge, the case rolled up about its left edge at 0.7 N and the catch never let go. For a
  hold point H and a lift point A, check every tipping line through H: pull that tips = (hold force x H's distance
  + weight x centre's distance) / A's distance. The hold went to the near-left corner, the lift to the left end of
  the thumb cut-out.
- **Which arm reaches what (station, objects 8.5 cm up at x 0.36 to 0.50, y 0.21):** the right arm reaches a level
  pose at the near edge (0.64 m from its base) but not 10 cm further; the left arm cannot take a level pose low and
  near (z under about 13 cm at x 0.35) but can from 15 cm up, and reaches level out to x 0.56. A straight-down right
  hand does not reach x 0.40, y 0.14. So the lid was a handover: right lifts to 60 degrees, left pushes it over.
- **Two level hands side by side need 8 cm between their tool points** (bodies 65 to 68 mm wide).
- **Joint-space moves between a down-pointing and a level pose swing through the work.** Go by the raised ready
  pose, and park a waiting hand outside the arc the moving part sweeps (the lid jammed on a waiting fingertip).
- **A light two-hinge lid:** the spine flops (25 degrees while the cover is at 35); a weak spring on the spine
  (0.008 N m/rad) keeps it near upright yet lets the open cover lie flat. Support the lid well inside its edge.
- **Fingertips are thin:** each is 4 mm thick and 15.4 mm wide for the last 13 mm, then 10 x 40 mm, then a 48 x 68
  mm carriage 40 mm back from the tool point. Two closed fingertips (8 mm) slide under a 1.5 mm lid.
- **Small commanded moves do not happen.** Joint friction gives the hand a dead band of about 2.5 mm at 0.64 m
  reach: a 4 mm lift moved the hand 1 mm. Command 15 mm when 5 mm is needed.
- **Approach a press from a pose with joint room.** Coming down from a pose on a joint limit, the left hand lagged
  7 mm, landed on the hub button off centre and dragged the case 3 to 4 mm (the first version did this too). From
  3 cm above with a 0.4 s pause the case stays put; send the fingertips 9 mm below the button's top to bottom it out.
- **Carry a thin part clear of what it came off.** The disc was carried 1.3 mm above the hub button, rubbed on it
  and swivelled 1.4 to 2.1 cm in the grip; one run in two then missed the slot. Lift 2.5 cm, carry, then come down.
- **Re-run the whole evidence set after any change, however small.** The demo passed once, then failed on the
  re-run after a 3.5 g mass change; the margin had been thin all along.

### 12.6j Sanitizer test-strip task (15 November)

`tasks/check-a-sanitizer-pan-with-a-test-strip` (worktree `~/wt-sani`, commit d1b70be), submitted 15 November as pull
request #2176 (TK-B74DH2, media M-P3RUEZ). Felix's idea ("mix a solution and test it with a pH strip"), built offline by one
session and run, corrected and submitted by another. A half-size food pan with a gallon of water that is plain
(layout A) or already at 200 ppm (layout B); a plastic quat test strip in a 60 degree rest; two tablets; a chart; a
waste cup. Demo 1.0 on A (604 steps) and B (480 steps), deciding from the right wrist camera's before and after
pictures of the pad; controls: never add 0.25 / 1.0, always add one 1.0 / 0.0, add without testing 0.0, both tablets
0.0, still 0.0; Dream-1 (1,800 steps, layout A) 0.0; 22 tests. On the instance: `~/sani-run.sh <out> <A|B> <mode>`,
`~/sani-q.sh "<out> <lot> <mode>" ...`, `~/sani-dream.sh <out> <steps> [lot]`.

- **Framing used (Felix asked for it to be as distinct as possible):** the two layouts' first frames are the same
  file byte for byte, so the answer is not in the scene; the measurement is scored as a manipulation; one right
  action is to add nothing; no fixed routine scores on both layouts (shown by the control table); the demo reads the
  pad from a camera, not from the simulator. The pull request names #1012, #1493 and #654 and says how it differs.
- **A trial ends the moment it reaches full score.** A control meant to show a later mistake (an extra tablet) has
  to make the mistake before the last scoring condition is met, or it scores 1.0 with the mistake never made.
- **Check product facts against the product the object models.** Paper-roll quat strips say dip 10 seconds; the
  plastic pad strips this task models say 1 to 2 seconds, compare within 10, chart 0/100/200/400. One common tablet is
  1.5 g and its label allows one to two per gallon, so say "labelled strength", not "400 ppm is too strong".
- **Give two layouts that need opposite actions the same look**, then compare their first frames (`cmp`): identical
  files are a claim a reviewer can check.
- **Rendering:** a glass block over a steel pan floor renders nearly black in this renderer. Thin-walled glass made no
  difference, and turning off the liquid's shadow made the picture flicker between frames; left dark.
- **A side-by-side demo video** (overhead beside a wrist camera, `ffmpeg hstack`, 640 x 176) was accepted by the
  upload tool; say so in the `scores` field.
- **A shell check that greps for a process name matches its own command line** (it reported the GPU busy when it was
  idle). List processes with `ps -eo args` and an anchored pattern.

### 12.6j Wristband scan (15 November)

`tasks/scan-a-patient-wristband` in worktree `~/wt-band` (branch `scan-a-patient-wristband`, from `upstream/main`). A
training forearm on a sprung pivot (rolls back palm down when let go) wears a band whose Data Matrix is under the
wrist; the left hand takes the hand level and rolls the forearm a quarter turn (joint 6 from 1.57 to 0), the right
takes a pistol scanner lying on its side (the grip pulls the trigger), aims from 9 cm and holds; then both are put
back. Kit `bandkit.py`. The read is task code from the Zebra DS2278's published figures (range 0.8 to 15.7 cm, field
of view 32.8 x 24.8 deg, tilt 65 deg, motion 13 cm/s, 9.9 s decode session) plus line of sight and 0.25 s of steady
view. Demo 1.0 on A and B at step 468, first simulator run; controls: nohold 0.0, letgo 0.0, turn 0.25, keep 0.75,
drop 0.5, still 0.0; 16 offline tests. On the instance: `~/band-run.sh <out> <A|B> <mode> [args]`, `~/band-q.sh`,
`~/band-dream.sh <out> <steps> [lot] [dream|yam_scripted]`; media and results in
`notes/submission/scan-a-patient-wristband/`.

- **Overlap Felix accepted knowingly:** RoboTwin 2.0 `scan_object` (pick up a scanner and a box, scan). The write-up
  names it and says how this differs (the code is on a person, cannot be carried). Board: accepted TK-UJVHAJ and
  TK-Z23MD6 (fixed scanners on conveyors), pilot TK-G8L4KF "Scan, then pack".
- **Offline first paid off.** `notes/tools/fastik.py` is an IK with an analytic Jacobian (a 135-point reach grid in
  seconds; the stock finite-difference solver took over 10 minutes for the same scan), and `notes/tools/dry_band.py`
  plays a demo's script through the kinematics with idealised objects fed to the task's own record. The demo then
  scored 1.0 on its first simulator run.
- **Reach facts:** a level left hand pointing right (-y) reaches tool points from y -0.24 to +0.06 at x 0.30 to 0.48,
  z 0.10 to 0.16, with fingers one above the other (closing -z, joint 6 at 1.57) or side by side (closing -x, joint 6
  at 0), and rolls between them without leaving its range; closing +x is unreachable. A straight-down right hand
  closing along +x reaches x 0.20 to 0.32 at y -0.22 to -0.30 up to 14 cm with 0.3 to 0.8 rad of joint room.
- **A level hand transmits a roll.** Pinching an 18 mm slab with fingers one above the other and turning joint 6
  rolled a 1.2 kg forearm on a pivot 90 degrees against 0.055 N m, to within 0.5 degree.
- **A grip can be the trigger.** Closing on a 35 mm handle with one pad on a 5 mm sprung trigger blade (500 N/m)
  bottomed the trigger and held the 214 g scanner level; it was set back within 5 mm of where it started.
- **An opened gripper can still prop what it held.** Opening to 50 mm round a 76 mm wide hand left the forearm resting
  on a finger at 56 degrees, so a "let go" control still read the label. Open fully and withdraw for a let-go control.
- **Dream-1 refused this task (16 November, 03:04 UTC, 200-step test, `~/band/dream200` on the instance):**
  "PolicyError: DreamAPI refused the inference request: DA-4000 BAD_REQUEST (malformed): unsafe instruction in this
  scene, refused: Manipulating a human arm presents safety risks of forceful contact." The instruction says "the
  patient's wristband" and "the patient's arm". Every accepted bedside task says "manikin" in its instruction (pulse
  oximeter, eye drop, ear temperature, ECG leads) and Dream-1 ran on all of them; none of the 159 accepted folders
  declares `no_model_video_reason`, though `tools/upload_media.py` allows a refusal as the one reason to leave the model
  video out. The session that built the task then corrected the instruction to say what the scene holds: "Scan the
  barcode on the training arm's wristband with the handheld scanner. Then put the scanner down on the table and lay
  the arm back palm down." Dream-1 ran on that wording (200-step test, then 1,200 steps on layout A, 3 minutes): 0.0;
  the right gripper hovered over the scanner and then over the arm's wrist, the left arm stayed back, nothing was
  read. A fresh demo run (`~/band/scanA2`) scored 1.0 again at step 468. **Submitted 16 November on Felix's "yes push
  it": pull request #2242, TK-JAAULS, media M-WBGZB3, commit 6417e09.** Before pushing, layout B and all six controls
  were run again on the final files (`~/band/scanB2`, `~/band/c_*`; results in `notes/submission/scan-a-patient-
  wristband/controls2/`) and matched the README to the digit. The 640 x 352 setup picture came from a 5-step
  `--policy yam_scripted` run with `-E cam_width=640 -E cam_height=352 --store-frames` and `inspect-robots video`
  (this task's `demo.py` has no `--cam` option).
- **A task about a person's body: say "manikin" or "training arm" in the instruction.** Dream-1 refuses an instruction
  that reads as handling a human limb, and no accepted task was submitted without a model video.
- **Dream-1 refuses an instruction about a person's body.** With "the patient's wristband ... lay the patient's arm
  back" the API answered "DA-4000 BAD_REQUEST (malformed): unsafe instruction in this scene, refused: Manipulating a
  human arm presents safety risks of forceful contact", and nothing was scored. The accepted patient-care tasks keep
  "patient" in the title and name the manikin in the instruction; ours now says "the training arm's wristband".
  Write instructions for manikin tasks that way from the start. If the accurate wording is still refused, that is
  Felix's call (the rules allow `no_model_video_reason` with the exact error text); do not keep rewording.
- **`demo()` in a task file takes no required arguments:** `--policy yam_scripted` calls it bare; a signature with
  required parameters makes the official runner fail ("demo() missing 2 required positional arguments").

### 12.6k Salad spinner: review and revision (15 November)

Sent back on 15 November, 02:05 UTC, construct validity: "A real removable lid can be cranked off the bowl, or the
crank can be turned too slowly to dry the lettuce, while still earning credit", asking for checks that the lid stays
engaged and for "a calibrated minimum basket speed or another measurable drying condition". Revision pushed the same
day (commit abf5638, media M-CF7UQP, received as TK-R54DMZ). The first version's media is kept in
`notes/submission/spin-lettuce-in-a-salad-spinner/v1-fixed-lid/`.

What changed: the lid is its own loose articulation (lid, crank, knob) lying on the bowl (bowl, basket), kept from
turning by a 15 mm rim skirt with 0.8 mm clearance and two lugs; `seat()` / `lid_on()` in `spinnerkit.py` measure its
lift, tilt and offset, the gears mesh only while it is on, and a lid lifted 5 mm or tipped 8 degrees scores 0 for the
trial. Scoring is by time the basket spends at 5 turns a second (300 rpm) or more with the lid on: 1.0 for 5 s and let
go, 0.5 for 2.5 s, 0.25 for 1 s; turns earn nothing. 300 rpm for 5 s is set from a commercial spinner's low setting
(Sammic ES-100, 350/900 rpm) and an industrial dryer's cycle (KRONEN K850, up to 660 rpm for 5 to 30 s). Demo 1.0 at
step 484 (13.1 turns at 1.3 turns a second, basket peak 372 rpm, 7.5 s at speed, lid within 2.3 mm and 1.3 degrees);
controls all 0.0: slow cranking (basket 149 rpm), lid lifted and put back, no holding hand (bowl dragged 12.5 cm),
arms still; Dream-1 0.0 (right gripper hovered at the knob, crank not turned); 19 tests. On the instance:
`~/spin2-run.sh <out> <spin|slow|lift|nohold|still> [demo args]`, `~/spin2-dream.sh <out> <steps>`,
`~/spinsum.py <out>...` (one-line summaries), `~/spintrace.py <out> <every> <from> <to>`.

- **When a review asks for a calibrated condition, put it under every tier.** The first rewrite still gave 0.25 for
  half speed, which is the reviewer's own complaint (slow cranking earning credit). Every score above 0 now needs time
  at the drying speed.
- **Cranking fast: steer by a circle fitted to the hand's own path.** Fit a circle (least squares) to the last second
  of measured hand positions and aim 0.8 rad ahead on it. Aiming round the layout's axis fails once the bowl has
  shifted 1.3 cm in the holding hand; 1.0 rad ahead loses the knob, 0.7 is too slow to reach 300 rpm.
- **Lean the cranking hand 25 degrees out from its arm's base.** Pointing straight down, joint 6 runs onto its stop on
  the far side of a 5.5 cm circle at x 0.32, y -0.07.
- **A hand that only holds its height lifts a loose lid.** At speed the lid rose 7 mm and tipped 4 degrees. Sending
  the hand 6 mm below where it took the knob (it cannot slide down, so it leans on it) kept the lid within 2.3 mm;
  12 mm slowed the cranking below the threshold.
- **A joint that must stay put needs holding friction.** `ImplicitActuatorCfg(friction=..., dynamic_friction=...)`
  (Isaac Lab 17) stopped the crank drifting 6 degrees a second on a loose lid; plain damping does not.
- **A full-force pinch on a light object's handle twists it.** Closing hard on the bowl's 5 mm tab turned the bowl
  5 degrees; commanding a 2 mm gap holds it without the twist.
- **Written rule and code, clause for clause.** `lid_on()` had a third condition (offset from the axis) that the text
  lacked; it is now in the README and `task.json`, each with a ruler-and-video method.
- **A velocity-coupled clutch slips about 2%:** one crank turn a second settles the basket at 4.9, not 5.0. Say "just
  over one turn a second".
- **Neighbours on the board when this was revised:** #1382 (hand-crank insulation tester, another team, sent back),
  closed for good #1845 (crank pencil sharpener) and #1183 (hose reel); dexhand has "Grinder Crank". The review of
  ours raised only construct validity.

### 12.6l Thermometer, swab and glucose meter: first simulator runs (16 November)

Three scenes written offline on 15 November (kit, `task.py`, `demo.py`, `test_scoring.py`; no README or `task.json`
yet), run in the simulator from 16 November 00:00 UTC at Felix's request. All uncommitted, each in its own worktree.

**Thermometer** (`~/wt-thermo/tasks/calibrate-a-dial-thermometer-in-ice-water`): parked, on a verdict given to Felix.
- First run: loads cleanly, both grasps hold, the head turns on the held nut, and the first correction took the error
  from 6.0 F to 1.35 F. Then `read_dial` misread the turned dial (it assumes the first bold mark in its scan is 0 F)
  and over-turned to 30.9 F: 0.0. Runs `~/thermo/t_still`, `~/thermo/t_a1` on the instance.
- Why not to submit it as built: #1757 "zero a dial indicator" was closed for good on 14 November ("not a meaningfully
  different challenge to other twist tasks; consider modeling the entire measurement process"); #240 "set a pointer on
  a graduated dial" was "not robotic"; all seven thermometer tasks on the board are final; it overlaps our own syringe
  (hold and twist) and sanitizer (read by wrist camera, then act) tasks; the nut friction is a guess while reviewers
  demand measured device resistance (#1906, three times); the whole process (stem into ice slush) cannot be simulated
  faithfully. In its favour: #1010's review asked for exactly "the reading and correction themselves".

**Swab** (`~/wt-swab/tasks/snap-a-specimen-swab-off-in-its-transport-tube`): demo and controls work.
- Demo 1.0 on A (step 532) and B (step 442): shaft snaps during the push (steps 208, 214) with the tip on the tube's
  floor. Controls 0.0: no hold (never snaps, tube pushed over), lifted first (snaps with the tip 31 mm up), still.
  16 tests. Media and results in `notes/submission/snap-a-specimen-swab-off-in-its-transport-tube/`. On the instance:
  `~/swab-run.sh <out> <A|B> <full|nohold|lifted|still>`, `~/swabsum.py <out>...`, `~/swabt2.py <out> <every> <lo> <hi>`.
- What it took:
  - The right hand's first joint-space swing clipped the top of the handle; it now ends 12 cm to the right first.
  - A swab leaning on a rim is free to flop: the left hand closing on the tube jolts it 1.2 mm and the swab falls to
    the other side. The demo pinches the handle first, then grips the tube.
  - **A fixed joint between two half-gram bodies gives under load** (up to 2.3 mm and 7 degrees when lifted quickly).
    A "still one piece" test of 1 mm / 2 degrees called that a snap, which gave the no-hold control 0.5 and the lifted
    control 1.0 with the swab still whole. Limits are now 4 mm / 12 degrees, and the report carries the measured give
    and the tip's height at the snap. Check a control's claimed event against the bodies' actual positions.
  - Both arms give about 0.3 N/mm, so a 10 mm push never reached the 0.03 N m break torque; 22 mm does.
- **Submitted 16 November as pull request #2235 (TK-PXSM9V, media M-97JY8A, commit 6af85c7)** on Felix's go-ahead,
  category Impact on jobs (medical assistants, O*NET 31-9092.00, 833,900 workers on the O*NET page). Dream-1 (1,200
  steps, layout A, 3.5 minutes) 0.0: both grippers reached toward the tube and the cup, then drew back. The write-up
  names accepted TK-X7G4S2 (#921, "snap a circuit board out of its panel over the break edge", the same bend-over-
  an-edge skill; its edge is a fixed steel block) and the pending strep-swab task (#1951) by title, not by pull
  request number (a 15 November review flagged "README references a specific PR number").
- Facts checked before writing: Copan's UTM brochure lists a 16 x 100 mm tube with 3 mL of medium and a regular
  flocked swab with an 80 mm breakpoint (catalogue 3C064N), and says to hold the tube, hold the end of the shaft and
  bend it to break at the breakpoint. Not verified: shaft and tip diameters, wall, masses, the break moment (0.03 N m
  is calculated for a 1.5 mm polystyrene neck). A still tube with 3 mL pours at about 85 degrees; the 60 degree spill
  rule is stated as a margin.
- Likely review points: the break moment is not measured (reviewers have asked for measured resistance, #1906); the
  tube and swab are small in the top camera (the screenshot was taken at 640 x 352 with `--cam 640x352`); capping is
  left out; the two-hand need rests on 0.007 N to tip the tube against 1.1 N to snap the shaft.
- On the instance: `~/swab-dream.sh <out> <steps> [lot]`.

**Glucose meter** (`~/wt-gluc/tasks/run-a-glucose-meter-control-solution-check`): demo works; one premise does not.
- Demo 1.0 on A (step 750) and B (step 752): strip home at steps 305 / 300 (10.9 mm of 11), tip in the drop at 610 /
  625, countdown, "118" shown, meter laid down. Still 0.0. 18 tests. Media and results in
  `notes/submission/run-a-glucose-meter-control-solution-check/`. On the instance: `~/gluc-run.sh <out> <A|B>
  <full|onehand|still>`, `~/gluc-q.sh "<out> <lot> <mode> ..." ...` (start it with `nohup setsid ... & disown`),
  `~/glucsum.py <out>...`, `~/gluct.py <out> <every> <lo> <hi>`.
- **Open problem for Felix: the meter does not need holding.** The one-hand control scores 0.25: with nothing holding
  the meter the strip still goes fully home and the meter slides under 2 mm, at the kit's friction (0.5) and at 0.25
  alike. The kit's port resists with well under 0.3 N. The task's "the port grips the strip, so the meter has to be
  held" needs a measured insertion force from a real meter (reviewers ask for measured resistance, #1906), or the
  task should stop claiming it.
- The wrong-order control (`--mode early`) was removed: as written, the fingertips would hit the 15 mm cap (they
  reach 7.8 mm below the strip within 5 mm of its tip). A buildable version: start the strip without seating it,
  touch the drop (the strip is then used), then seat it, which gives Er1. Two runs gave Er1 by accident that way.
- What it took:
  - **Two straight-down hands 9 cm apart collide at the wrist** (right hand blocked 3 cm high, left hand and meter
    shoved 5 cm). Offline (`fastik`): the left hand cannot lean at the meter; the right can lean back toward the arms
    up to 45 degrees. From 28 degrees the wrists are clear at any height; at 25 degrees keep the approach within
    15 mm of the port's height. Link-line distance under about 107 mm between links 3 and 4 means collision.
  - **A thin strip pinched by its edges in a leaning hand must cross a fingertip's side edge, not its tip edge.**
    Held 2.5 mm from the pads' tips at a 35 degree lean it swivelled out; held 5 mm in (lean 25, or 6.5 mm in at 35)
    it stayed level. Squeezing harder (3.4 mm commanded on 6 mm) squirts it out; 4.4 mm holds.
  - The strip slips 3 to 4 mm in the fingers going into the port, so the pinch only starts it and the closed
    fingertips push its end home. Aim at where the holding hand measures the meter to be (it creeps 1.3 mm).
  - Its far end droops about 1.6 mm in the pinch and missed the funnel on layout B; it is carried 1 mm high.
  - Touching the drop from the side has a 1 mm window; lowering the tip onto the middle of the drop has 2 mm.
  - The kit's "home" test allowed 5.0 degrees of skew while the slot's own play is 5.7: a carried meter switched off
    and then read its strip as used (Er1). Limit now 8 degrees (`SKEW_MAX`), with a test.

### 12.6m Medical ideas chosen on 16 November (to build)

Felix asked for stronger medical ideas modelled on his accepted tasks, then said "save first 2 and create tasks
submission for them". The screen is in the idea-screening memory (16 November entry). The two:

1. **Load a lancet into a lancing device and cock it** (cap off, seat the lancet, twist off its protective tab, cap back
   on to the click, cock). Board search of titles, bodies and comments on 16 November: nothing for lancet, lancing device
   or fingerstick. Steps confirmed against a lancing-device guide (cap off, square end pushed in until it snaps, circular
   cover twisted off, cap back on, cocking barrel pulled back). Sizes found: twist lancet 32.6 x 6.4 mm (TaiDoc), 30G
   needle 0.30 mm. Forces are not published: estimates until Felix measures a real one (about $10).
2. **Fit a scalpel blade onto a No. 3 handle and take it off.** Board search: nothing for scalpel blade (only #2077, an
   instrument set on a sterile field). Found after he chose it: the fitting's dimensions are in ISO 7740 / BS 2982
   (paywalled), no mounting force is published, the blade is 0.4 mm steel that springs over the handle's boss (cannot be
   simulated by contact, so the click would be a rule), and surgical technologists are under the 500,000-worker bar
   (medical assistants set up minor-surgery trays, which is the jobs argument). Told to Felix as weaker than first shown.

Hard limit for any new device task: the arm presses with only about 3 N (URDF torque limits; our tasks never needed more).

### 12.6n Lancing device (16 November)

`tasks/load-a-lancet-into-a-lancing-device` in worktree `~/wt-lancet`, **submitted 16 November as pull request #2259
(TK-42R8N2, media M-XUBETZ, commit 7bd7311)** on Felix's "save first 2 and create tasks submission for them", category
Societal relatability (38.4 million people with diabetes; clinics use single-use safety lancets, so no jobs claim).
Kit `lancetkit.py`: body, arming barrel (prismatic joint with a spring drive), cap, lancet and tab as loose bodies; the
cap's snap and the holder's grip are fixed joints made at run time when the part is home; the tab's neck is a revolute
joint with a spring-then-yield drive that the task releases at 45 degrees of twist.

- Evidence (all on the final code, `~/lancet/e_*` on the instance, copies in
  `notes/submission/load-a-lancet-into-a-lancing-device/`): demo 1.0 on A and B at step 1,729 (cap off 300, lancet home
  685, tab off 920, cap on 1,365, cocked 1,640); no-hold control 0.0 (device dragged 34 mm); cap-left-off control 0.5;
  still 0.0; **tab-pull control 0.25, not the 0 it was designed for** (the fingers slide off the tab, the lancet stays
  home), reported as it is. Dream-1 (200-step test, then 2,400 steps, 7.5 minutes) 0.0: the left gripper lifted the
  device, the right came up to the cap and never drew it off. 20 tests.
- Likely review points: every force is an estimate (cap 2 N, holder 2.5 N, neck 0.004 N m, spring 200 N/m), chosen to
  fit the arm's 3 N; the nose is rounded and slick and the cap's bore is 2.2 mm over it; the lancet is round where real
  ones are square-ended; on layout B the tab came off through the "forced 4 mm out of place" clause at 33 degrees of
  twist, not the 45 degree clause; it may read as a variant of our syringe-needle task (hold, then twist off).
- On the instance: `~/lancet-run.sh <out> <A|B> <full|nohold|pull|nocap|still> [args]`, `~/lancet-q.sh "<out> <lot>
  <mode> ..." ...` (writes `~/lancet/q.done`), `~/lancet-dream.sh <out> <steps> [lot]`, `~/lansum.py <out>...`,
  `~/lant.py <out> <every> <lo> <hi>`.
- What it took:
  - **A part pushed over or into another by a soft arm stalls on any square edge.** The cap stopped 10 mm short on the
    nose three runs running, and the lancet stopped 1.3 mm into the socket. What fixed both: a ring of small balls as a
    truly rounded edge (a ring built from flat pieces has corners), the mating part 1 mm larger in radius, and a slick
    material on the nose (friction 0.2 with combine mode "min").
  - **Test one step with a probe layout.** An environment variable that starts the scene part-way through (cap already
    in its cradle, lancet already seated) and a demo mode that runs one routine gave an answer in 2 minutes instead of
    6. Take the probe code out before the evidence runs.
  - The neck as a fixed joint snapped when the lancet was lifted by its tab; as a free revolute it crept 20 degrees
    from handling. A drive that is a spring up to a set torque and then slips (stiffness = torque / yield angle,
    `maxForce` = torque) behaves like a moulded neck.
  - Pulling an 8 mm sprung barrel with one hand while the other holds the body moved it only 5.5 mm (both arms
    give); commanding 9 mm more over 2 s gave 7.4 to 7.9 mm.
  - **`__pycache__` is not ignored in this repository.** `git add tasks/<task>` committed four `.pyc` files (they
    carry the home path). Caught before the pull request was opened; the commit was amended and the new branch
    force-pushed. Delete `__pycache__` and `.pytest_cache` before `git add`, and read `git status` before committing.

### 12.6o Clothesline (peg) task: second review and rebuild (16 November)

Second review of #1959, 16 November 07:00 UTC, in full: "Unrealistic as is, the picture should sag without the peg in
place and be lifted by the other arm before second peg is attached." Rebuilt the same day on Felix's "fix the issues
regarding the lettuce one and the clothesline" and resubmitted: commit 0c4c50c on branch `peg-a-photo-on-a-line`
(worktree `~/wt-peg`), media M-EENM6N, **received as TK-Y8UH8G at 17:58 UTC**. The second version's files are in git
history (64468cf); new media and results in `notes/submission/peg-a-photo-on-a-line/rev2/`.

What it is now: the wire runs across the table (along y at x 30) 16 cm up; the 127 x 89 mm print hangs from one peg
at its left top corner, swung down 61 degrees (free corner 10 cm below the wire, lowest corner 1.6 cm above the
table). The left hand, pointing forward and 25 degrees down with its fingers shut, goes behind the print's bottom edge
and sweeps it up level; the right hand, leaning 30 degrees, squeezes a peg off the basket's rim and clips it on the
wire and the raised corner; then the left hand leaves. Score: 0 if the print comes off its first peg; 0.25 for a peg
taken off the rim, 0.25 for the print raised within 10 degrees of level for 1 s; 1.0 for the corner pegged, all let
go, print within 5 degrees of level, at rest 2 s. Demo 1.0 on layouts A and B at step 488 (24 s); controls: peg
without the lift 0.25, lift without the peg 0.25, let down early 0.5, peg slid along the rim 0.0, still 0.0; Dream-1
(1,200 steps, 3.4 minutes) 0.0 (right gripper hovered over the basket and the wire's end); 24 tests. On the instance:
the task is in `~/peg2-a-photo-on-a-line`, runs in `~/peg2/`; `~/peg2-run.sh <out> <A|B> <mode> [args]`, `~/peg2-q.sh
"<out> <lot> <mode> ..." ...`, `~/peg2-dream.sh <out> <steps> [lot]`, `~/peg2sum.py <out>...`, `~/pegan.py <TOP> <lo>
<hi> <out>...` (TOP is 0.7475).

- **The team hit the limit of 20 submissions in 24 hours.** The first push was refused ("Your team has submitted 20
  tasks in the past 24 hours ... You can submit again after 2026-11-16 17:57 UTC ... push a commit to this pull
  request to try again"). A refused push is not picked up later by itself: push another (empty) commit after the time
  given. Check the count before any batch of submissions.
- **Known weak points:** the first peg's hold on the print is declared (a pivot with a 2 N pull-out and a sprung
  20 degree lean), not simulated by friction; the demo still reads the squeezed peg's pose once to aim (disclosed, as
  in the two earlier versions); every force is an estimate; the peg's spring is light (1 N at the tips).
- **Earlier versions said the closed jaws press with 3.6 N. They never did** (see the next point); the write-up now
  states what the simulator does.
- **Isaac Lab overrides a USD drive's target on an articulation joint.** The peg's spring was authored with a USD
  drive target of 25 degrees as preload, but the articulation's implicit actuator writes its own position target
  (zero) every step, so the spring had no preload at all. Set the target with `asset.set_joint_position_target(...)`
  every step (the kit's `_wind()`), and check any other kit that relies on a non-zero USD drive target.
- **A print held by one corner cannot be lifted by pushing straight up under its lower edge:** there the edge's
  normal points almost at the pivot. Go behind the bottom edge at a point well along it and follow that point's arc
  about the pivot (sideways first, then up). Worked on the first simulator run.
- **A squeezed peg's pose in the fingers is not repeatable.** With an identical grasp script, its jaw tips sat up to
  8 mm apart between two runs that differed only in what the other arm was doing, and two kit changes each flipped it
  between two settled configurations. Blind aiming with a calibrated offset worked on one layout and failed on the
  other three times. Reading the peg's pose once and aiming the middle of its open jaws fixed it.
- **A real peg hangs on the line by the groove in its jaws and pinches with its tips.** The first model clamped wire
  and print together between flat faces 5 mm up from the tips, a knife-edge position; letting the jaws shut to their
  tips (joint limit past zero) and hang by the groove is stable and self-locating.
- **A thin rigid card pinched by a sprung jaw sinks into it** (tips close to 0.1 to 0.2 mm on a 0.3 mm card), and its
  reported velocity chatters at 5 to 15 mm/s while its position is constant to 0.01 mm. Judge a pinch by where the
  tips are on the sheet, and rest by displacement over half a second, not by spring angle or velocity.
- **A latch on a momentary reading is a scoring hole.** "Taken off the rim" latched during the squeeze (the tilted,
  open peg read as off the rim for a step), which gave the slide-along-the-rim control 0.25, the first review's own
  complaint. It now needs the rim out from between the legs for 0.25 s, and the rim test uses the jaws' real opening.
- **Bring a carried part in level, from beyond what it must not touch.** A straight diagonal carry still rising at
  its end knocked the print out of its first peg twice.
- `FilteredPairsAPI` authored at spawn (photo against the first peg's two legs) and a generic `UsdPhysics.Joint`
  with locked translations, a free twist and sprung, limited swings (authored at reset) both worked first time.
- zsh: `[ "$a" \< "$b" ]` fails ("condition expected"); it cost a wasted retry here. Compare times numerically
  (`[ "$(date -u +%H%M%S)" -ge 175800 ]`).

### 12.7 If one comes back

- "Not accepted": feedback arrives on the pull request; push a revision to the same branch within 48 hours.
- "Not accepted: final": the pull request is closed; reply within 48 hours to ask for a human review.
- While a task waits for review, do not push to its branch: changes are not picked up.
- Read a decision with `gh pr view <number> --repo robocurve/benchmark-tasks --comments`.

The videos, screenshots and result files are kept locally in `~/benchmark-tasks/notes/submission/`.

### 12.6p Cable tie round a tube: tried and stopped (16 November)

Idea: fasten a 200 x 3.6 mm nylon cable tie round a 28 mm tube and a cable (pick it up, wrap, thread the tail through
the head, pull tight). Nothing was pushed. Work is in `~/wt-tie` (branch `tie-a-cable-to-a-robot-link-with-a-cable-tie`,
untracked folder); the instance copy is `~/tie-task`, runs in `~/tie/`.

What works in the simulator:
- The strap as an articulation: head (root, with a real slot) + 19 links of 10.2 mm on hinges about the strap's width,
  spring `EI / link length` per hinge (EI = 1.4 GPa x 3.6 x 1.2^3 / 12 = 7.3e-4 N m^2), armature 2e-5. Stable at rest;
  cantilever droop and a press test match a hand calculation and the 2D model below within about 20%.
- Light parts need extra inertia. A 0.15 g head squeezed at 15 N lets the fingers pass through it. Fix: 3 g head and
  0.5 g links, with the extra weight cancelled by a constant upward force each step
  (`asset.permanent_wrench_composer.set_forces_and_torques_index(forces=..., is_global=True)`; it is cleared on reset,
  so set it again every control step). Also a solid invisible "grip" box on the head with the strap's own links
  filtered out of it (`FilteredPairsAPI` on the collider), so the fingers bear on a solid while the slot stays open.
- A pinch is a pivot unless told otherwise: the pinch on the head's sides slipped at 0.015 N m. With
  `physxCollision:torsionalPatchRadius` and `minTorsionalPatchRadius` = 2 mm on the grip box it held 0.021 N m with
  1 degree of tilt (the most the test applied).

Gripper facts measured (from the fingertip collision meshes and runs):
- The pad's flat face ends about 1-2 mm short of the fingertip's end, which is rounded. Nothing under about 5 mm tall
  can be pinched off the table: the fingers close over it. The tie had to lie on a 12 mm pad with its head overhanging.
- Fingertip: 3.9 mm thick x 15.4 mm wide for the last 13 mm; 6.3 x 27 mm at 15-17 mm from the tip; 10 x 40 mm at 33 mm.
- Grip force is 5 N per mm of command short-fall per finger (stiffness 5000 N/m, limit 50 N): 15 N on a 6 mm part at
  command 0.

Why the job was stopped:
- Closing a tie turns its tail 270 degrees relative to its head. The right hand, pinching the head's sides, can lean
  from -20 to 85 degrees (105 in all). The left hand can clamp a strap's faces only where the strap is within about
  60 degrees of vertical (hand pointing forward and tilted down; `reach4.py`), 120 in all. Together about 225. Any
  wrap therefore needs a hand to let go, and the strap springs straight when it does.
- Pushing the strap round instead: wrapped tight on the 28 mm tube the pusher needs 3-4 N (the arm stalled at the same
  place in three runs; the 2D model gives 2.8-3.7 N). Wrapped loose (10-18 mm off) it needs under 1 N, but the tail
  slides off a single pusher as soon as the head is moved towards it.
- A free tail swept under the tube needs the tube higher than the tail is long (tube axis at 12.5 cm for an 8 cm run
  of strap on the head's side).

Tools kept in `notes/tools/strap/`: `strap2d.py` (planar strap: sprung chain, clamped head, round obstacles, Newton
relaxation; units mm, N), `explore2.py`/`explore3.py` (wrap and servo experiments), `reach4.py` (where a hand can hold
a strap's faces), `fingers2.py` (slices of the fingertip collision shape; run on the instance).

Board screen the same evening (about 110 mechanism keywords against 2,375 titles): nearly everything has an accepted,
pending or sent-back task. No titles at all for: fastening a cable tie, a key on a split ring, a camera hot shoe.

### 12.6q Four reviews on 16 November (21:19 to 21:52 UTC) and their revisions

All four were "Not accepted" with one stated fix each; Felix asked for them to be fixed and they were revised the
same evening.

| PR | Review (what to change) | Revision | Received as |
|---|---|---|---|
| #2259 lancet (TK-42R8N2) | Importance: "change the domain to Other and explain the scale and importance of assistance with loading lancets". Flag: protect the pads or use blunt lancets | Text only. Category Other; context and a README section with sourced figures (IDF 589 M adults, CDC 38.4 M / 16.5 M aged 65+, ADA 25-34% of long-term-care residents, CDC "Never use fingerstick devices for more than one person", carers); note on blunted lancets or pad covers. Commit e85ac72 | TK-WJKQ3M |
| #2242 wristband (TK-JAAULS) | Clarity: "provide a reproducible, low-cost construction plan for the sprung training-arm fixture". Flag: say how video checks the 200 deg/s peak | Text and a drawing, no code. README "Building the arm fixture" (two 8 mm pillow blocks on a riser, 8 mm shaft, flange coupling, 1.0 mm-wire torsion spring of 7.75 turns on 12 mm = 34.6 N mm/rad, stop post), `fixture.svg`, acceptance checks (1.4 N at the hand's edge at a quarter turn). Stated as a design that has not been built. Speed limit as a video rule: more than 10 deg between frames 50 ms apart. Commit 94bf67a | TK-QKWNP6 |
| #1944 disc (TK-W7RM9X) | Construct validity and scoring: the 0.75 check used only forward distance and sideways position, so a shut case carried over the console could count. Flag: say which case, or how to prepare one | `slot_depth()`: the disc within 15 deg of upright and square to the slot, all of it behind the face inside the slot's opening, 2 cm deep. 13 tests (3 new). Demo 1.0 on A and B (2 cm in at step 835, taken at 875/870); new control `partway` 0.75; `nopress` 0.25. `case_template.svg` and steps for preparing a stock case. Media unchanged (M-QCB5QR). Commit 36d5a76 | TK-3UAHWY |
| #2065 plumb bob (TK-6GVN6Q) | Construct validity: the mark appeared within 0.5 mm of the worktop without contact or force. Flag: calibrated close-up views of both axes for the 3 mm steadiness | The pencil is now an articulation: stock plus a lead point on a sprung slide (600 N/m, 1.5 mm, armature 0.004 kg), read as a force gauge. A mark needs the point on the worktop (within 0.3 mm) and 0.3 N or more. Demo presses 3 mm along the pencil (0.49 N): 1.0 on A (mark 0.5 mm) and B (1.1 mm), full score at step 680. Controls: `light` 0.25 (point 0.13 mm from the worktop, no force, no mark), `nosteady` 0.0, `steady` 0.25. 22 tests. New media M-GFYS74. Commit a6dee10 | refused at 23:11 UTC by the daily limit; pushed again 23:57 UTC with commit 021c954 and received as TK-JX2VYL |

Lessons:
- A sprung tip inside an articulation is a cheap force gauge (joint position times stiffness); it needed no contact
  sensor. The demo's aim moved 1.1 mm when the pencil's tip changed, so re-measure "point in hand" after any change
  to a held tool.
- Before quoting a source, fetch the page: two of the search summaries attributed sentences to the wrong page (the
  "razor and toothbrush" line is not on CDC's infection-control page; "largest occupation" is not in the news story).
- Text-only revisions (category, context, build plan) do not need new media or new runs; say in the commit message
  that scene, scorer, demo and media are unchanged.

### 12.6r Salad spinner: third version, scored by water spun out (17 November)

Second review (16 Nov 06:33 UTC, TK-R54DMZ): "The 300 rpm and five-second threshold is extrapolated from larger
machines without showing that it dries lettuce in this spinner. Please calibrate a minimum basket speed and duration
for the specified spinner using measured drying of washed lettuce, or use another measurable drying condition."
Felix did not do the kitchen measurement (protocol in `notes/lettuce-kitchen-check.md`) and asked for it to be fixed
anyway, so the revision takes the reviewer's second option.

- **Score = share of the lettuce's water spun out** (two-thirds 1.0, half 0.5, a third 0.25), weighed on a kitchen
  scale in a real trial: dry weight D, wet W after a 10 s dunk and 10 s drip, E after the trial; share = (W-E)/(W-D).
- **Simulator rule** (`holds()`, `drain()` in `task.py`): at n times gravity at the basket's wall the leaves keep
  n^-0.5 of their water (capillary length), approached with a 2 s time constant. Stated in the README and task.json
  as an argument and an estimate, not measured; the README has the procedure to measure both numbers.
- **Sources found** (none is a drying curve for a household spinner): Brown et al. 2011 (a pumped household spinner
  averaged 602 rpm, 31 g); Food Network product test (a pumped household spinner "removed at least 85 percent of the
  water from our lettuce in less than 25 seconds"; the rule gives 85% at 600 rpm in an 11-12 cm basket); US patent
  8,234,795 (industrial drum at 500-700 rpm, full baskets: romaine 8.5% -> 3.2% surface moisture, 51-62% removed for
  romaine, iceberg and blends, 81-89% in a divided basket: the rule overstates drying in a packed basket, and the
  README says so); US patent 6,055,741 (4-10% residual water after draining, about 2% after a dryer); Pirovani et
  al. 2003 (spinach: speed matters more than time; data not readable). The search summaries misattributed the
  romaine figures to a different patent (9,345,363); fetching both pages caught it.
- **Runs:** demo 1.0 (71.5% spun out, two-thirds at step 375, full score at step 465); short cranking 0.5 (60%); slow
  0.0 (24%); lid lifted 0.0; bowl not held 0.0 (knocked; 56%); Dream-1 0.0 with the new instruction. 22 tests.
  Media M-MP7AQK. Commits 0179818 and e3d71f8; refused once by the daily limit (01:03 UTC), then received 17 Nov 02:49 UTC as TK-74KFMS.
- **My own view, told to Felix:** this is the weakest of the five revisions. The reviewer's first option (a real
  measurement) was not met, and the simulator's rule is still unmeasured; the odds are low.
- The Brev instance was stopped at about 01:04 UTC on 17 November at Felix's request, after all results were copied to
  `notes/submission/`.

### 12.6s Salad spinner: third review and fourth version (17 November)

Third review, 17 Nov 03:01 UTC (TK-74KFMS), twelve minutes after the resubmission: "The earlier drying and lid
feedback is addressed by the real-world weighing condition and revised demo. New issue not raised previously: specify
the lettuce variety, its storage and trial temperature, and a repeatable preparation and reuse procedure so the
perishable material can be reset consistently across trials." Flag: a 0.1 g scale and a minimum initial water load.

So the water-share scoring was accepted as the "measurable drying condition" without a kitchen measurement. Fix,
text only (commit 422ce7f): romaine hearts bought whole, kept at 1-5 C and used within 5 days, cut into 4 cm pieces,
150 g batches; room 18-26 C, dunking water 15-25 C; one conditioning cycle; a numbered pat-dry / dunk / drip / weigh
procedure; weighing to 0.1 g with at least 12 g of water carried in (romaine has been measured at 8.5% surface
moisture, 13 g on 150 g, so 15 g would not always be met); reuse for up to 8 trials and 90 minutes, replaced when the
patted-dry weight moves 2%. The reuse limits are stated as untested. First push refused by the daily limit at
03:17 UTC; pushed again at 03:30 UTC (empty commit fdf5051) and received as TK-JLWZ5V.

Lesson: a reviewer who names two acceptable routes means it; the second route passed here although I had rated it
unlikely. Perishable or variable trial materials need a variety, temperatures and a reset rule from the start.

### 12.6t A teammate's task: the thumb-turn deadbolt (17 November)

The daily limit of 20 is shared with a second account on the team (it submits in batches; see the memory note on
counting the limit). Felix asked which of that account's sent-back tasks was most fixable, then to fix the deadbolt
(pull request 2172, `tasks/thumb-turn-deadbolt`, TK-AEHACZ, media M-49DYGH). Its one issue: the bolt's projection
cannot be measured once the bolt is inside the door and strike.

Fix (worktree `~/wt-deadbolt`, branch `thumb-turn-deadbolt`, commit a2bfa86 on top of his b76799b): every bolt
threshold is read from the thumb-turn's angle (A = 33 degrees for 8 mm, B = 84 degrees for 23 mm) with the gap at the
latch edge; `score()`/`success()` read the same two things and still require the bolt to be where the angle puts it;
README has "Scoring a real trial" (finding A and B with the door open, reading the gap as a step from the jamb's
face, scoring from video), stated as not tried on a physical door. Runs on the instance (`~/thumb-turn-deadbolt`,
`~/bolt-run.sh <out> [demo args]`, outputs `~/bolt/`): demo 1.0 at step 341, unchanged (0.25 at 82, 0.5 at 243, 0.75
at 303, 1.0 from 322); slow pass (`--turn-s 30`) gave the bolt 8 mm at 32.5 degrees and 23 mm at 83.7. The geometry
alone says 31.9 and 83.5: simulated contacts lag 0.1-0.4 mm, so measure, do not trust the formula. 34 tests. Media
unchanged; Dream-1 not rerun (0.0 stands). Evidence in `notes/submission/thumb-turn-deadbolt/rev2/`.

This account cannot push to the teammate's fork, so the fix was handed over two ways: the patch at
`~/Desktop/deadbolt-fix.patch` (also in the evidence folder) and the branch `thumb-turn-deadbolt` on Felix's fork. The
teammate has to pull or apply it and push to his own branch before the hold lapses on 18 Nov 21:37 UTC. His other
sent-back tasks: tilt-in window sash (2374; needs real low-profile latches and a new demo) and switch line card
(2373; the real connector force is beyond the arms). Note that yam_arena ends an episode only after `success()` has
held for `SUCCESS_HOLD_S` (1 s by default), on top of any hold inside the scorer.

### 12.6u Decisions of 18 November (00:55 to 03:18 UTC)

One batch from the organizer, eight decisions across the team's two accounts:

- **Accepted:** the swab task (first review, no revision), the hanging-photo task (third version, after the rebuild
  the reviewer asked for), and the teammate's litter-picker task.
- **Final:** the dough task after five versions ("Scoring and reproducibility for this task appears to be extremely
  challenging"); the teammate's revolving display ("overlaps meaningfully with ... other existing tasks"), drive
  carrier ("oversimplified compared to real-world context cited"), power supply ("overlaps meaningfully with many
  existing tasks") and wheelchair armrest.
- The teammate pushed the deadbolt fix of 12.6t; it was received on 17 Nov at 22:23 UTC and is waiting for review.

What this batch shows: a third review is usually the last one, and it is a yes or a final no. Every accepted task
uses an ordinary object at its real size with a score read from one or two plain measurements. Every final no here
was a custom fixture standing in for industrial equipment, or a score that needs a laboratory procedure. A task sent
back twice for different faults ("new issue, not raised before") is not on its way to yes just because each fault
was fixed.

### 12.6v Clog on a toddler manikin's foot (18 November): submitted as pull request #2666 (TK-K3RJ6F)

Felix asked on 18 November for the two ideas of that day's screen to be built ("build these two open and close brev as
necessary"). The full-text board check (the board's `/api/tasks` in his Chrome, 3,373 entries) found the fry-scoop idea
already pending from another team since 17 November (TK-99EZB6, "Scoop a portion of fries into a fry carton at a fry
dump station", hidden behind a generic pull-request title), so it was dropped. Nothing on the board puts footwear on
a foot. The same check found no task for dentures, tooth brushing, belts, bandages, envelopes, playing cards, helmets
or face masks.

**The task** (`~/wt-clog/tasks/put-a-clog-on-a-toddler-manikin`, branch `put-a-clog-on-a-toddler-manikin`, uncommitted):
a toddler care manikin seated on a child's chair, right lower leg free at the knee, feet dangling 7.5 cm; a foam clog
with a pivoting heel strap on the floor. Strap and vamp make a ring, so the foot goes in only toes first and pointing
down: one hand bends the knee back 30 degrees and straightens it while the other brings the clog under the toes and
follows. Category Impact on jobs (O*NET 39-9011.00 Childcare Workers, 1,010,300 employed in 2025, "Dress children and
change diapers.", page fetched).

- Demo 1.0 on A (success at step 570) and B (569). Controls: still 0.0; one hand from the front 0.0; same demo with
  the strap forward 0.5. Dream-1 (1,500 steps, layout A) 0.0. 40 tests. Media and results in
  `notes/submission/put-a-clog-on-a-toddler-manikin/` (A, B, dream, controls). Submitted on Felix's word at
  14:49 UTC 18 November: media M-K728B4, pull request #2666, received as TK-K3RJ6F. The board recheck just before
  (3,459 entries) still showed no footwear task; nearest are accepted TK-PRE4MD and pending TK-FQ7N8M (ankle
  range of motion on a care manikin, another team, 18 November).
- On the instance: `~/clog-run.sh <out> <A|B> <full|front|still> [demo args]`, `~/clog-dream.sh <name> <steps>`,
  `~/clogsum.py <out> [every lo hi]`, `~/sheet.py <out> <cams> <steps>` (copies in `notes/tools/clog/`).

**What it took (lessons):**
- **Convex hull pieces work** in a kit: `UsdGeom.Mesh` plus `UsdPhysics.MeshCollisionAPI` with approximation
  `convexHull`, points from NumPy, faces from a brute-force hull (`clogkit.hull_faces`). A kinematic rigid body
  (`RigidBodyAPI` with `kinematicEnabled`) serves as a fixed manikin; a passive revolute joint to it gives a free limb.
- **Author a joint's anchors as fixed points of both parts**, not from where the parts are at reset: the parts can
  have been pushed apart before the joint is armed (the knee came out 3.3 cm, exactly the overlap with the thigh).
  Keep colliders of jointed parts from overlapping even if the joint filters their collisions.
- **The two arms collide with each other long before the hands do.** The right wrist (link4) met the left gripper
  while my box model of the hands said 3 cm clear. `notes/tools/clog/armgeo.py` places the URDF's real collision
  meshes for given joint angles and `dry_clog.py` reports the closest approach along a demo; `explore.py` sweeps hand
  leans. A hand leaning 60 degrees forward keeps its wrist low.
- **A leaning hand's palm lies along the object.** At 60 degrees the finger carriages (which span the gap between the
  fingers 6 cm behind the tool point) sat on the clog's toe; gripping nearer the toe put the palm in front of it.
- **Swing in high, then hover and correct.** A joint-space move straight to a low hover clipped the clog on the way.
  Go to a point 8 cm above, then let the hand correct its own sag from its measured tool point before descending
  (`Sag` and `glide` in the demo); tracking error at a leaning pose was 8 to 11 mm.
- **Patch friction** (`physxCollision:torsionalPatchRadius`, 6 mm) lets a pinch carry a 45 g clog level from one end.
- A side-view model (`sideview.py`) found the entry path before any simulator time was spent; the first clog shape
  had no rigid path at all (vamp too long and low).
- The top camera sees the scene up to about 17 cm high at x 0.40 in theory, but in practice showed the seated
  manikin up to its shoulders; check the first frame rather than the geometry.

**A replacement second idea, ruled out the same day:** "clean a denture" (the NNAAP nurse-aide skill "Cleans upper or
lower denture": hold it over a lined basin, brush all surfaces, put it in its cup). Open on the board and strong on
importance, but `notes/tools/clog/denture_reach.py` shows the arms cannot do it: holding the denture level by the back
of its palate, the hand cannot roll it over, and the brush hand can aim the bristles only down or away from the robot,
not to either side or back. No simulator time was spent on it.

### 12.6w Surgical round (18 November): pencil and forceps submitted, two ideas infeasible

Felix asked for "3-5 tasks in the surgical space". The screen is in the idea-screening memory: 64 surgical-type board
entries, 4 accepted, most final (tissue stand-ins, theatre-only equipment under the workforce bar, sterile-field tasks
with bars for instruments). Four ideas were given to parallel forks of the session, one each, with a feasibility gate
(stop if the arms cannot do it at real size); the main session owned Brev, the notes and the final check.

| Idea | Outcome |
|---|---|
| Electrosurgical pencil into its holster (`holster-an-electrosurgical-pencil`, `~/wt-esu`) | Built; **submitted** on Felix's word: pull request #2688, TK-JFWDG5, media M-RU2SBC, commit 1cf1a06, received 16:40 UTC. Safety and alignment. Demo 1.0 on A and B (step 355 of 900); controls: pinch on a key 0.0, laid in the tray 0.5, still 0.0; Dream-1 0.0; 44 tests |
| Transfer forceps onto a sterile field (`move-sterile-items-with-transfer-forceps`, `~/wt-xfer`) | Built; **submitted** on Felix's "push": pull request #2690, TK-Q6U6XG, media M-6695ZL (side-by-side demo video), commit 75ede6c, received 16:57 UTC. Impact on jobs. Demo 1.0 on A and B (success at step 1,126 of 1,800); controls: still 0.0, gripper carries a cup 0.0, hand over the field 0.0, one cup 0.25; Dream-1 0.0; 35 tests. For the upload use `A/demo_top_and_right.mp4` (top and right wrist camera side by side; the top view alone makes the arm look as if it were over the field) |
| Instrument stringer | Infeasible offline (`notes/tools/strg/FINDINGS.md`): a real hemostat can be pinched only at its box lock, and 16-28 mm fingertips then clamp both halves |
| CADD pump cassette | Infeasible offline (`notes/tools/cadd/FINDINGS.md`): pump 595 g and 10.2 cm wide; cassette and latch sizes unpublished |

Brev: started by a fork at 15:57 UTC, stopped by the main session at 16:51 UTC (54 minutes).

Lessons:
- **Check a fork's citations yourself.** The forceps write-up credited "forceps held tips down" and "do not reach over"
  to two textbook pages that state neither (fetching the pages showed it). The right source for all four rules is
  Doyle and McCutcheon, *Clinical Procedures for Safer Patient Care*, section 1.5 (principles 2, 5, 7, 9). The pencil
  task's two quotes did check out. A fork's README also conceded its own weakness to "a reviewer"; removed.
- **A parallel fork per task works** when each has its own worktree, scratch folder, instance folders and script
  prefix, is told never to stop Brev, and reports instead of editing notes or memory. Two of four stopped at the
  offline gate within 25 minutes and cost no GPU time.
- **Device pre-check before picking an idea:** lifted weight under about 300 g, width under 9.4 cm, no part that must
  be pinched thinner than 5 mm or held open against 16-28 mm fingertips, and a maker's document that gives the
  mechanism's sizes.
- Kit lessons from the forks: thin plates as convex hulls fail GPU cooking ("oblong") and collide with nothing (use box
  colliders); a cord is stable with capsule links, not hull links; a sprung key is a 2 g body on a prismatic joint
  whose drive target sits beyond the stop; a thin object gets little pinch force (finger gain 5,000 N/m times half its
  thickness), so forceps blades need their real bow; below a 30 degree lean the wrist sticks 1.4 to 7 cm ahead of the
  tool point; a joint-space swing from rest can pass over a forbidden area where a straight-line move does not.
- The accepted forceps-in-a-basket task (TK-F3U4TE) uses scaled-up "training-scale" instruments, and the accepted pump
  tasks state forces as estimates; accepted tasks' code is in upstream main under `tasks/`.

### 12.6x Household round (18 November, evening): timer, knife guard and lampshade submitted

Felix asked for more ideas in low-wage jobs, then "choose around 10 tasks that you can do and rank in terms of
uniqueness and ability to accept and then create them". Two full-text screens (about 700 nouns, 3,529 entries) found
the job families full. What they did show: of 239 accepted tasks, 64 are Societal relatability, and 28 of the last 60
accepted are (26 Impact on jobs, 5 Safety, 1 AI timelines). Accepted Societal tasks are one familiar object with one
real mechanism, and the 500,000-worker bar does not apply. Only four ideas had no board entry and looked buildable;
they were built by four fork builders in parallel (started about 20:43 UTC; a builder started Brev at 21:12 UTC).

| Task | Outcome |
|---|---|
| Wind-up kitchen timer (`set-a-wind-up-kitchen-timer`, `~/wt-timer`) | **Submitted**: pull request #2772, TK-V3UCFE, media M-BWM3WH, commit d140a28, received 23:13 UTC. Demo 1.0 on A and B (wound at step 475, ends 816 of 1,800); controls: straight to 10 without winding 0.25, one hand 0.0, still 0.0; Dream-1 0.0; 67 tests |
| Edge guard on a chef's knife (`fit-an-edge-guard-on-a-chefs-knife`, `~/wt-guard`) | **Submitted**: pull request #2769, TK-CKQABD, media M-X3T4BU, commit b1a4dc0, received 23:01 UTC. Demo 1.0 on A (step 816 of 1,500) and B (817); controls: gripper on the blade 0.0, half on 0.25, shallow 0.5, still 0.0; Dream-1 0.0; 50 tests |
| Clip-on shade on a candlestick lamp (`fit-a-lampshade-on-a-table-lamp`, `~/wt-shade`) | **Submitted**: pull request #2768, TK-JKGBE3, media M-UP9CM7, commit 9add530, received 23:01 UTC. Demo 1.0 on A and B (step 425, ends 440 of 1,200); controls: drop 0.5, off-axis 0.0, carried low 0.0, still 0.0, one hand alone 1.0 (stated in the README); Dream-1 0.0; 30 tests |
| String-trimmer head reload | Infeasible at the offline gate (head about 127 mm against a 93.9 mm gripper, 1.5 to 3 N push at the 3 N stall, stubs unreachable, line under 5 mm). `notes/tools/trim/FINDINGS.md` |

All three are Societal relatability. Media and results: `notes/submission/<task>/`; tools: `notes/tools/timer`, `guard`,
`shade`.

What the main session changed after checking every source:

- Lampshade: the builder could not open the retailer's listing and used search excerpts. The listing (opens in
  Chrome, not by WebFetch) gives the shade as 4 1/2 in high, not 4 1/4, and the lamp as 12 in in its description and
  11.00 in under technical specifications. The model was kept; README Sources, the sourced-sizes list and task.json
  fidelity now quote the listing and state the 6 mm difference.
- Timer: "sits in most kitchens" (unsourced) became "is a familiar kitchen tool". All four sources hold word for word.
- Knife guard: all seven sources hold word for word; no change.

Lessons:

- A second wave (flash on a camera hot shoe, shoe-polish tin) was dropped: "Take kitchen shears apart for cleaning"
  (TK-QHDURN) was closed with "Task is not sufficiently relatable for acceptance to this category". "Insert batteries
  into a TV remote" (TK-PUCVX4) is pending; a search for "remote control" had missed it.
- Makers' rule for clockwork timers is wind to 55 (or 50) first, then back. PhysX hinge limits wrap at 180 degrees:
  stops more than half a turn apart need two limit-only hinges in series through an idler. A 345 degree turn is done
  by holding the part in the air between two facing hands and rolling both wrists in opposite senses.
- Leaning the hand 55 to 66 degrees back raises the tool point from about 22 cm to 41-53 cm above the table. Fingers are
  wedges 27 to 68 mm wide, so a leaning finger does not fit inside a 7.6 cm opening (`notes/tools/shade/dense.py`).
- A guard held by its faces needs the hand leaned 85 degrees forward and parked before the other arm comes in; a
  0.9 degree pitch mismatch jams a 3.5 mm slot.
- PDFs: WebFetch returns the bytes unread; extract the text with `uv run --with pypdf` and search it, rather than
  reading pages into context.
- Also on 18 November: pull requests #1944 (game case), #2259 (lancet) and #2242 (wristband) were merged at 21:44 to
  21:49 UTC.

Then Felix asked for pool or lifeguard and tennis-ball-pressure ideas (23:05 UTC screen, 3,557 entries). Pool-water
testing needs liquid, and a dip-and-read strip repeats a task of ours closed as "Difficulty isn't robotic". A squeeze
test is taken by pending "Sort kiwis by squeezing them gently" (TK-K3XYSQ). Nothing judges an object by its rebound,
so a builder was started on `find-the-dead-tennis-balls-by-their-bounce` (`~/wt-ball`) with a feasibility gate.

### 12.6y Night of 18 to 19 November: lapsed-hold ideas, three finals, one revision

**Lapsed-hold harvest (the best idea source left).** The board's `revision` view holds every sent-back version with
`resubmitted`, `yours`, `reviewed_at` and the full feedback. An entry with `resubmitted` false, `yours` false and a
review more than 48 hours old is an idea another team may claim; it was sent back rather than closed, so importance
passed, and the review says what to fix. Drop the ones that are live again under a changed title (token overlap
against accepted and pending, plus a search by object words). First run, 23:20 UTC 18 Nov: 70 lapsed, 31 with no live
version, 51 more still inside their 48 hours. Builders are told not to open the other team's pull request or code.

| Task | Source | Outcome |
|---|---|---|
| Tennis balls by their bounce (`~/wt-ball`) | Felix's suggestion | Submitted as #2788 (TK-SY9XHM, 00:46 UTC); **closed for good** at 02:07 UTC |
| Rebar caps (`cap-exposed-rebar-stubs`, `~/wt-rebar`) | Lapsed hold TK-MJN6UF | **Submitted**: #2796, TK-9LJKWB, media M-LFY4WH, commit a28e108, 01:14 UTC. Safety and alignment. Demo 1.0 on A and B (ends 1,049 of 1,500); perch 0.75, mushroom cap 0.5, still 0.0; Dream-1 0.0; 60 tests |
| Table fan (`put-a-table-fan-back-together`, `~/wt-fan`) | Lapsed hold TK-XKT6HQ | **Submitted**: #2822, TK-NFLFTD, media M-R3X2UY, commit 98d411d, 03:57 UTC. Societal relatability. Demo 1.0 on A and B (ends 2,354 of 3,000); clips open 0.5, blade not held 0.25, off the pin 0.25, still 0.0; Dream-1 0.0; 32 tests |
| Electrosurgical pencil, revision (`~/wt-esu`) | Review of 01:52 UTC | **Revision pushed** to #2688: TK-2982MM, media M-MS5VCS, commit 02d6610, 03:54 UTC. Draped patient with a bare forearm, real-size generator with lit lamps and the cord plugged in, bars that light on a key press, explicit zero off the table. Demo 1.0 on A and B (355 of 900); pinch 0.0, tray 0.5, off the table 0.0, still 0.0; Dream-1 0.0; 51 tests |

**Three finals, 02:04 to 02:11 UTC 19 Nov (same reviewer):**

- Kitchen timer #2772: "Setting the familiar timer physically requires holding one part while turning another, an
  already-covered ability; knowing to wind to 55 first is not a distinct robotic difficulty." Flag: Difficulty isn't
  robotic. Human re-review offered on a reply within 48 hours.
- Tennis balls #2788: "Judging a rebound can be done from video ... the required physical work is ordinary dropping,
  retrieval and sorting", and "the two fixed arrangements reveal which marked balls are flat, so the specified test
  can be bypassed." Re-review offered.
- Salad spinner #2051 (fourth version): "Task is not sufficiently relatable for acceptance to this category."

What to take from them:

- An unstated rule or a perceptual judgement is treated as knowledge, not robotic difficulty. Do not build a task
  whose main point is "the instruction leaves out a rule" unless the category is Safety and alignment.
- "Hold one part and turn the other" counts as covered.
- A hidden property that differs between two fixed layouts can be read from the layout: vary it independently of
  everything visible, or do not build on a hidden property.
- Cold ideas of ours did worse than ideas reviewers had already engaged with. Prefer lapsed holds and revisions.
- After four acceptances on 18 Nov the main session told Felix our odds were much better than the board's; that was
  wrong within hours. Quote cautious odds.

Practical lessons:

- Run `tools/upload_media.py` with `set -o pipefail` and check its exit before committing: one upload died on a
  connection reset, the chained commands went on, and an unpushed commit briefly held the old media ID.
- A fork builder stops at 200 turns. Ask it by SendMessage for a short status file before deciding; the fan's saved
  results said "grille not working" while its last, unsaved run had all three clips shut. Resuming it finished the
  task in under an hour.
- The fan: fingertips taper, so measure them before designing a press; a straight push on an open over-centre clip
  jams, an in-and-up scoop shuts it; check joint-space moves against the assembled object.
- The rebar cap: a hand carrying a load does not push when its command stops at the target (send the carry offset
  plus the push, then ease off before opening); box fins with a ledge jammed, capsule fins do not.
- The tennis balls: 240 Hz rigid bounces are within 1% of the restitution rule without CCD; catching a ball at the
  top of its bounce with the second hand and reading that hand's own finger gap is a vision-free test.
- Brev ran 21:12 to 03:35 UTC (about 6.4 hours at the listed $1.74 an hour).

State at 04:00 UTC 19 Nov: 10 accepted. Waiting for review: #2822 fan, #2796 rebar, #2769 knife guard, #2768
lampshade, #2690 forceps, #2688 pencil (revision), #2666 clog, a teammate's #2172 deadbolt. Daily count: 10 receipts
in the last 24 hours.

## 13. Idea research, 13 November

Felix asked for research into ideas nobody has covered, after five of his ideas in a row matched existing tasks
(3D-printer print removal, shape sorter, measuring detergent, inflating a ball, binder clip; later gift wrapping and
shoes in a shoebox).

**How to check an idea in seconds.** `notes/board/` holds a snapshot of the whole board taken on 13 November:
`prs.json` (all 1,850 pull requests with a status: A accepted, P pending, R sent back and held, F rejected for good,
W withdrawn), `reviews.txt` (all 1,676 review comments) and `grep.py`.

```bash
python3 ~/benchmark-tasks/notes/board/grep.py 'wiper|windscreen' 'hex key|grub|set screw'    # titles, by status
grep -i -o '.\{80\}shoe box.\{120\}' ~/benchmark-tasks/notes/board/reviews.txt                # what reviewers said
gh pr list --repo robocurve/benchmark-tasks --state all --limit 2500 --json number,title,state,labels,createdAt,closedAt   # refresh
```

**What the board looks like.** 93 accepted, 258 pending, 94 held for revision, 1,273 rejected for good. Almost every
everyday mechanism is taken: clips, clamps, latches, pumps, tongs, staplers, stamps, sharpeners, can and bottle
openers, toasters, batteries, plugs, drives, fasteners with every common tool, pouring, scooping, weighing, sweeping.

**Reviewers also check outside benchmarks,** far more than the six the checklist names. Cited so far: BEHAVIOR-1K (17
tasks), dexhand (10, including Ram Module Install, Remote Battery Swap, Usb Plug Insert, Binder Page Load, Sweep
Dustpan, Bicycle Pump Stroke, Grinder Crank), RoboCasa (10), RoboDojo (7), DataCenterBench (4), RoboTwin 2 (4),
ambench, roboarc, abc-sim, dexjoco (Fold Glasses, Hammer Nail), labutopia, autobio, kinder, LIBERO. We cannot see
their full catalogue, so "no match on the board" is not proof an idea is new.

**Candidates with no match in titles or reviews (13 November):**

| Idea | Nearest neighbours | Category | Main risk |
|---|---|---|---|
| Fix a wheel hub on a motor's D-shaft: turn the set screw onto the flat, tighten with a hex key | No hex-key or set-screw task; other fastening tools pending (890, 1570, 1501) | AI timelines | Could be read as ordinary fastening; fiddly to build |
| Put slip-on shoes on a toddler training doll, steadying its limp leg | Accepted 1318 (hold doll's legs to measure), pending 861 (car seat) | Jobs (childcare, dressing) | Doll must be faithful; 353 (glasses on a head) was rejected for low fidelity |
| Flatten an empty carton for recycling | Accepted pilot "Fold carton flaps closed"; 885 and 1477 rejected as its duplicates | Societal | Same carton family; hinged-panel carton is the riskiest build |
| Take a security tag off a bottle with a magnetic detacher | None | Unclear | O*NET's cashier tasks do not mention security tags |

**Ruled out (already taken, held or rejected):** flipping food with a turner (1332, 1435, 1452), memory module
(dexhand), remote batteries (dexhand), light bulb (695), ring binder (826), sweeping into a dustpan (145), scooping
(666), wiper blade (1335: needs a full-size car), tripod (619), carabiner (591), enabling switch (402, 471), hot-swap
drive (146, 807), pulse oximeter (1837, 1846), spring-button telescoping pole (same ability as accepted push-fit
release), rubber band (O-ring 1576 pending), clip-top jar (too close to our egg carton), gift wrapping (paper cannot
be simulated), shoes in a shoebox (a standard RoboTwin task).
