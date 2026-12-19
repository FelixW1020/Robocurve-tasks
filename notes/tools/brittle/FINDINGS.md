# Break a sheet of brittle with a mallet: ruled out offline (19 November 2026)

Idea: a set sheet of peanut brittle (or toffee, or hard candy) lies on its tray; the robot breaks it into pieces
with a small mallet, hard enough to crack it and gently enough that no piece leaves the tray. Category would have
been Societal relatability. No board entry prepares candy or breaks brittle.

Stopped at the offline gate by a fork builder after about seven minutes. No simulator time, no Dream-1 credit, Brev
not started. Written up by the main session from the builder's report. Tool: `gate.py` (the calculation; run
`python3 gate.py`).

## Why it fails

A simulator probe would not change any of these.

| Problem | Detail |
|---|---|
| A blow's force depends on the time step | A 100 g mallet head at 1 m/s carries 0.10 N s. That is about 200 N on real candy if it stops in 0.5 ms (an estimate), 24 N at 240 Hz and 6 N at 60 Hz. A breakable joint rated by force would answer to the simulator's step rate, not to the candy. |
| A rigid sheet on a rigid tray does not bend | Real brittle flexes within about 0.8 to 1.9 cm of the blow (from estimated stiffnesses). Rigid tiles of 4 to 6 cm are larger than that, so the load on a bond depends on how the solver spreads the tray's reaction: 0 to 0.75 N m for the same blow. |
| No real strength to hold the model to | Two searches found no fracture strength for brittle, toffee or hard candy. Assuming 1 to 10 MPa gives a bond strength of 0.3 to 3.4 N m (5 cm bond, quarter-inch sheet), so the threshold would be chosen to make the demo work. |
| The result cannot be seen | Tiles whose bonds have let go still lie edge to edge: a photo shows an unbroken sheet unless cracks are drawn by a rule. A straight-down blow gives a supported tile no sideways motion, so "too hard and pieces fly" would not happen by physics either. |

## What does pass

The arms can strike. `yam_arena/constants.py` limits the shoulder joints to 5.5 rad/s and the wrist joints to
20 rad/s, so a mallet head can reach 1 to 2 m/s. The 3 N stall applies to slow pushes only.

## Sources the builder fetched (through the page fetcher's summary)

- onceuponachef.com/recipes/peanut-brittle.html: "quickly spread into a ¼-inch layer"; "Let cool completely, about
  30 minutes, then break into pieces." No tool is named.
- en.wikipedia.org/wiki/Toffee_hammer: "A toffee hammer is a very small hammer designed for breaking up sheets or
  slabs of hard toffee". No size or weight.
- From search summaries only: recipes break brittle by hand; one cracks it with a mallet on a cutting board or in a
  bag.

Everything except the quarter inch is an estimate: strength, stiffness, contact time, head mass and speed.

## Variants considered

- A scripted fracture with drawn cracks works mechanically, but both the fracture and its visibility become rules,
  which reviewers reject.
- A scored slab struck where it overhangs a board gives real bending, but it is not a documented way to break candy
  and is the same action as the accepted "Snap a circuit board out of its panel over the break edge".

## Lessons

- Breakable joints model fracture honestly only for a slow bend over a real span, which is snapping. They do not
  model breaking by impact.
- Before designing a task around "strike to break", ask what the final photo would show.
- The arms' joint speed limits (5.5 rad/s shoulder, 20 rad/s wrist) allow fast swings; force is the weak point, not
  speed.
