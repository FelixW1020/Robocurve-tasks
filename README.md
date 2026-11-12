# What gets a Robocurve task accepted

Working notes on the quality bar for `robocurve/benchmark-tasks`. Snapshot: 12 November 2026.
Read this before choosing, designing or submitting a task. It is local only (excluded from git) and must
never go into a pull request.

## Sources

| Source | What was examined |
|---|---|
| Accepted tasks | All 91 task folders on `upstream/main` at `7e7fafb`: every `task.json` read, every README and code file measured by script, several read in full. |
| Reviewer feedback | 2,398 pull-request comments from 9 to 12 November: 73 acceptances, 290 "Not accepted" (sent back) and 1,246 "Not accepted: final". |
| Task board site | The Guide (categories, review checklist, FAQ), the Submit page and the board's counters. A task's page on the board shows its `task.json` fields, two videos and the screenshot, nothing more. |

Counts below are measured. Sections 6 and 8 are my reading of the evidence. Acceptance comments carry no
reasons, so "why it passed" is inferred from what accepted tasks share and from what rejections cite.

The companion file [accepted-tasks.md](accepted-tasks.md) lists all 91 accepted tasks with category, run
limit and instruction. Check a new idea against it first.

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
