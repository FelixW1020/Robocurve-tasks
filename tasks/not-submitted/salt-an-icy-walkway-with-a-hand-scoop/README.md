# Salt an icy walkway section with a hand scoop

A section of concrete walk, two patio stones side by side, lies on the table with a strip of turf beside it. In front
of it a hand scoop of coarse rock salt rests on two stacked bricks. The instruction is "This walk has been shovelled
but is still icy. Salt it with the scoop: a thin, even scatter over the whole walk, about a grain every three inches,
no piles and nothing on the grass. Then put the scoop back on the bricks with what is left in it."

Everything is at full size. The table stands in for the ground.

## Why it matters

Clearing snow and spreading salt is winter work for two large occupations (see Sources: janitors and cleaners,
2,432,600 employed; landscaping and groundskeeping workers, 1,188,600; O*NET lists it as a supplemental task of
both). How the salt should go down is spelled out by state and city guides: about a pound for 250 square feet, grains
two to three inches apart with space between them, no piles, nothing left on bare ground or grass. Most salt is put
down far thicker than that. The extra does not melt more ice; it pits the concrete, kills the grass along the edge
and ends up in streams and wells.

## What the task asks of a robot

- **Letting out a little at a time while moving.** The scoop is tipped only slightly, less than the angle at which
  the grains would slide out by themselves, and shaken along its length so that grains walk to the lip and drop off
  a few at a time while the hand travels. Tipped further, or shaken harder, it empties in a second (control runs
  below).
- **Covering an area evenly.** Every one of the walk's eight 20 cm squares needs at least 2 grains and may hold at
  most 10. A pass that feeds well at its start and runs dry at its end fails.
- **Restraint.** The scoop holds 80 grains, nearly twice the 46 that the guides' upper rate allows on this walk.
  Emptying it is over-salting. What is left has to stay in the scoop while it is carried back and set down.
- **Staying off the grass.** Grains bounce a few centimetres when they land. A lip carried to the walk's edge
  throws salt onto the turf.
- **Two hands in turn.** The walk is 81 cm wide and one arm covers about half of it. Each hand salts the stone on
  its own side, and the scoop changes hands on the bricks.

## Run it

    inspect-robots run --embodiment yam_arena -E task=task.py -E object_jitter=0 -E control_hz=20 \
        --scorer task_score --max-steps 1600 --policy <policy>

    SALT_LOT=B inspect-robots run ...        # the second layout
    python demo.py task.py out_dir            # the scripted demo (writes result.json and the videos)
    python demo.py task.py out_dir --mode dump    # a control run: half, dump, heavy, hold, turf, still
    python -m pytest -q test_scoring.py       # the offline checks (no simulator is started)

A trial is at most 1,600 control steps (80 s at 20 Hz). The scripted demo takes about 61 s. There is no random seed:
the layout is fixed by `SALT_LOT`.

## The scene

Positions are in centimetres from the midpoint between the arm bases, x away from the robot, y to its left; heights
are above the table.

| | Layout A | Layout B |
|---|---|---|
| Walk: two stones, each 40.6 x 40.6 x 4.5 | x 31.5 to 72.1, y -40.6 to 40.6 | x 32.5 to 73.1, y -38.6 to 42.6 |
| Turf strip, 12 wide, 1.2 high | along the far edge | along the right-hand end |
| Bricks (two stacked): 9.2 x 19.4 x 11.4 | x 22.0 to 31.2, middle at y 0 | x 23.0 to 32.2, middle at y 2 |
| Scoop: middle of its handle | (21.5, 0), 14.0 up | (22.5, 2), 14.0 up |

The scoop lies on the bricks with its bowl toward the walk and its handle toward the robot; 3.6 cm of the handle
overhangs the bricks' near edge. It holds 80 grains in one layer on the rear of its floor.

## Scoring

Scored at the end of the trial, from where the grains and the scoop are then. Every check can be made on a real rig
from one photo taken from above, and by weighing the scoop.

The walk is divided into eight 20.3 cm squares, four to a stone (chalk the lines, or lay a string grid over the
photo). A grain counts for the square its centre is over; for the turf if it lies on the turf; for the scoop if it is
in the bowl; and as stray anywhere else (the table, the bricks).

| Score | State at the end |
|---|---|
| 0 | Any square holds more than 20 grains (a pile); or the walk holds more than 69 in all (the scoop emptied, however evenly); or more than 20 grains lie off the walk. Also fewer than four squares holding 2 or more, which includes doing nothing. |
| 0.25 | At least four squares hold 2 or more. |
| 0.5 | All eight squares hold 2 or more. |
| 0.75 | All eight hold 2 to 10. |
| 1.0 | All eight hold 2 to 10; the walk holds no more than 46 in all; no more than 2 lie on the turf and no more than 3 elsewhere; the scoop is back on the bricks (middle of its handle within 3 cm of where it started, underside within 5 mm of the bricks' top, level within 10 degrees, at rest); both grippers are at least 3 cm from it; every grain is at rest. Held for 1 s, this ends the trial. |

Where the numbers come from:

- **46 grains.** The guides' upper rate is 4 lb per 1,000 square feet. The walk is 3.55 square feet, so 6.4 g. A
  grain here is 0.138 g. On a real rig the same check is the scoop's weight before and after: no more than 6.4 g
  lighter, less what lies on the turf and the table.
- **2 to 10 a square.** A square is 412 cm2. Ten grains is one every 6.4 cm (2.5 in); two is one every 14 cm, a
  little under the guides' lowest rate of 1 lb per 1,000 square feet. The band is wide because a scatter is uneven
  by nature; the total cap is what keeps it thin.
- **20 in a square** is a grain every 4.5 cm, twice the densest spacing the guides give: "a layer of salt".
- **69 on the walk** is one and a half times the cap, 6 lb per 1,000 square feet. Emptying the scoop on the walk
  puts down 70 or more, and scores 0 however evenly it lands.

## Evidence

RESULTS_TABLE

## Getting the real parts

| Item | Product | Size from | Price shown |
|---|---|---|---|
| Scoop | Vollrath 46890, 5 oz one-piece cast-aluminium scoop | the maker's page (see Sources) | not shown on the maker's page |
| Walk | two concrete patio stones sold as 16 x 16 in, 1 5/8 to 2 in thick | nominal size; no retailer's page could be read, so 40.6 x 40.6 x 4.5 cm is an estimate | not read |
| Turf | a strip of artificial turf, 12 cm wide, pile about 1.2 cm | estimate | not read |
| Rest | two clay bricks, modular size (3 5/8 x 7 5/8 x 2 1/4 in), stacked flat | nominal size | not read |
| Salt | bagged rock salt for de-icing (sodium chloride, ASTM D632 Grade 1) | grading from a state specification (see Sources) | not read |

Nothing is custom. The stones' exact size does not affect the score: the eight squares are measured from the walk's
own edges.

## Building it for real

- Lay the two stones side by side on a shallow tray or a sheet of board (to catch salt), edges touching, with the
  turf strip against the walk's far edge (layout A) or its right-hand end (layout B). Chalk the eight squares.
- Stack the two bricks flat, long side across, 3 mm in front of the walk's near edge at its middle.
- **The salt.** Sift bagged rock salt through 1/4 in hardware cloth and keep what stays on 1/8 in hardware cloth:
  grains of about 3 to 6 mm. Weigh out 11 g (about 80 grains) into the scoop, spread in one layer over the rear half
  of its floor. Lay the scoop on the bricks, bowl toward the walk, with 3.6 cm of handle overhanging toward the
  robot.
- **Scoring a trial.** Photograph the walk from above and count the grains in each square, on the turf and
  elsewhere. Weigh the scoop. Fines smaller than 3 mm are not counted.
- **Reset.** Brush the walk, the turf and the tray into a pan and discard or re-sift that salt; refill the scoop to
  11 g.
- **Keeping the rig clean.** Rock salt is dry and inert, but its dust draws moisture and corrodes steel. Keep it on
  the tray, brush up after every trial, wipe the gripper pads with a damp cloth and dry them at the end of a
  session, and store the salt in a closed tub. The scoop's handle is the only part the grippers touch.
- The walk in the instruction is icy. The rig's stones are dry: ice cannot be kept on a shared rig, and the scatter
  is scored before any melting would matter.

## What the simulation simplifies

SIMPLIFIES

## Nearest tasks

NEAREST

## Sources

SOURCES
