PROBE: (1) do 2 mm prongs carrying the fastener's 53 to 111 N spring stay stable and spread on the bar by contact; (2) do pliers held only by a squeeze on their handles stay put in the hand well enough to put a 4 mm prong tip into a 4.9 mm hole.

# Cleco fasteners: offline gate (22:00 UTC 19 November 2026)

Written by the main session from the builder's message (the builder's own Write was refused: "Subagents should
return findings as text, not write report files"). Nothing here was checked by the main session yet.

**Gate: passes on paper; two questions left for a simulator probe (line one).** Brev started by the builder at
21:58 UTC. Worktree `~/wt-cleco` created; kit being written.

## Pliers
- Weight 8.4 to 9.9 oz (238 to 281 g): three retail listings, through a search summary.
- Length 190 mm: one UK distributor, through a search summary.
- Sprung pliers exist: "Clecall Spring - Loaded Standard Cleco Pliers ... now includes a spring"
  (aircraftspruce.com/catalog/pnpages/12-03807.php, through the fetcher's summary).
- ESTIMATES from the photo "Cleco Tool for fitting temporary fasteners.jpg" (Wikimedia Commons, CC0), scaled by
  190 mm: jaw seat 32 mm from the pivot, handles 149 mm, span open 74 mm at 120 mm from the pivot, lever ratio 3.75,
  squeeze up to about 30 N.
- Against the robot (93.9 mm opening, 50 N, about 300 g): all three fit, with little room.

## Fastener
- K series 3/16 in: "Gold (brass) 3/16 (4.8)" (en.wikipedia.org/wiki/Cleco_(fastener), fetched).
- Distributor listings (omegatec.net; search summaries only, the pages returned 403): #10 drill, grip 0 to 1/4 in,
  clamping force 12 to 25 lb.
- Mechanism (Wikipedia, fetched): "a plunger on the top, a spring, a pair of step-cut locks, and a spreader bar".
- ESTIMATES from the photo "Cleco fastener extended.jpg" (Commons, CC0): body about 10 mm across, flange 13.5 mm,
  travel 12 to 13 mm, overall 63 mm. No maker's drawing found.

## Reach (tools `cleco-reach2.py`, `cleco-reach3.py`)
- Right hand level, pointing left, fingers closing vertically (pliers on edge, fastener pointing down): works with
  the grip at x 24 to 32 cm, y -8 to -2 cm, 15 to 18 cm up; joint room 0.2 to 0.4 rad. Nothing at y -14 cm.
- The strips' top face is about 11 cm above the table on a bench block.
- Left hand level reaches x 34 to 40 cm.

## Importance
- BLS, May 2023 (three pages fetched by the builder): aircraft structure assemblers 29,810; sheet metal workers
  116,190; aircraft mechanics 137,630. Together 283,630, UNDER the 500,000 that reviewers ask of a jobs task.
- Nearest board task: another team's pop rivet task (sent back for a named rivet product). No Cleco entry.

# Outcome (about 23:00 UTC 19 November 2026): STOPPED at the simulator probes, not buildable honestly

Written by the main session from the builder's final report. Nothing committed, pushed or uploaded; no Dream-1
credit used; about 35 minutes of simulator runs. `~/wt-cleco` holds `clecokit.py`, `task.py`, `demo.py` only
(`clecokit.py` contains the invented flat handles). Logs: `sim-logs.tgz` here.

- **Probe 1, the fastener alone: works as physics.** The plunger follows the listed 12 to 25 lb spring (70 N presses
  it 3.9 mm, 90 N 8.4 mm, 105 N 11.8 mm); the prongs close past the spreader bar and are wedged apart by contact on
  release. Solver aid: heavier bodies (60, 40, 20 g) with the extra weight carried by a force.
- **Probe 2, pliers held by a squeeze on their two handles: fails.** Round handles with an 8 N opening spring: rolled
  9 degrees, yawed 22 degrees on lifting, shot out when squeezed empty. Flat-topped handles 12 mm wide with a 15 N
  spring: stayed in the hand but sat 5 to 22 degrees off and 4 to 40 mm from where commanded; the fork needs about
  1 mm and never touched the fastener. That second shape is invented: the photo shows stamped steel lying in the
  pliers' plane, narrow on the edges the pads would press.
- The clamp in the holes was never shown. A two-handed hold needs more than 50 N at any reachable grip point.

Lessons:
- Two flat pads on a scissor-type tool's handles give no stiffness in roll or yaw; the tool's own opening spring is
  the only grip force until the jaws are loaded. Squeeze-handle tools (pliers, riveters, crimpers) are out for these
  grippers unless one handle is fixed to something.
- Gram-scale jointed parts under 50 to 100 N need heavier bodies with their weight carried by a force.
- Arms-still rigs that release a spring at once knock thin loose plates through thin fixed ones.
