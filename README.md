# What gets a Robocurve task accepted

Working notes on the quality bar for `robocurve/benchmark-tasks`, and on what we learned building our first
task. Snapshot: 12 November 2026. Read this before choosing, designing or submitting a task. These are
private team notes: keep them out of any task pull request, because review is blind.

**Updated 19 November 2026:** section 3.6 analyses all 2,824 pull requests and the 278 accepted tasks, and
section 6.1 says what changed. Where they disagree with the older numbers below, they are the current picture.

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
- **Ask before spending credit.** Dream-1 ($20 total) and Brev ($200 total) cannot be topped up. A full Dream-1 run
  costs about 7 minutes of credit; the Brev L40S bills while it is up.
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

1. **Watch the open pull requests.** For each of #1858, #1861, #1933, #1944, #1959, #1971 and #1973:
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

**Update, 19 November (section 3.6):** 2,824 pull requests, 279 accepted (10%). On a first review 6% are
accepted, 26% sent back and 68% closed for good. 42% of accepted tasks got in on a second to fifth version.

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

**Update, 19 November:** "the idea is fine" overstates what a sent-back review means. Of second reviews after a
sent-back first, 15% accept, 45% send back again and 41% close the task for good, sometimes on importance.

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

Data: all 2,824 pull requests with their review comments (GitHub GraphQL, `tools/research/an1.py` to
`an4.py` in this repository), the 278 accepted `task.json` files in upstream main, and category counts from the board. All comments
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
two thirds of their acceptances came after a revision. Our own account with the most decided tasks stands at 9 accepted of 20
(45%).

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
| Take capped needles off syringes | `remove-syringe-needles` | https://github.com/robocurve/benchmark-tasks/pull/1861 | TK-FWUSLL (third version) | M-8FRDWT | Revision 2 submitted 14 Nov, waiting for review |
| Mix a bowl of dough with a spoon | `mix-a-bowl-of-dough` | https://github.com/robocurve/benchmark-tasks/pull/1933 | TK-SKZK58 (revision) | M-Q7Y83N | Revision submitted 14 Nov, waiting for review |
| Load a game disc into a console | `load-a-game-disc` | https://github.com/robocurve/benchmark-tasks/pull/1944 | TK-4TNZXT | M-9BSE4V | Waiting for review |
| Clip a photo's corner to a wire with a peg | `peg-a-photo-on-a-line` | https://github.com/robocurve/benchmark-tasks/pull/1959 | TK-KAFGTJ (revision) | M-2J8ZCD | Revision submitted 14 Nov, waiting for review |
| Hang ornaments on a stand | `hang-ornaments-on-a-stand` | https://github.com/robocurve/benchmark-tasks/pull/1971 | TK-YTP2SE | M-4FNRHK | Waiting for review |
| Close a swing-top bottle | `close-a-swing-top-bottle` | https://github.com/robocurve/benchmark-tasks/pull/1973 | TK-FFD5AU | M-YLFZU6 | Waiting for review |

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

### 12.7 If one comes back

- "Not accepted": feedback arrives on the pull request; push a revision to the same branch within 48 hours.
- "Not accepted: final": the pull request is closed; reply within 48 hours to ask for a human review.
- While a task waits for review, do not push to its branch: changes are not picked up.
- Read a decision with `gh pr view <number> --repo robocurve/benchmark-tasks --comments`.

The videos, screenshots and result files are kept locally in `~/benchmark-tasks/notes/submission/`.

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
