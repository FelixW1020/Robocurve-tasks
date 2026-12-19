# Lampshade task: what the offline work found (18 Nov 2026)

- **Reach height depends on how the hand leans.** A hand pointing straight down reaches a tool-point height of about
  0.22 m near (x 0.2 to 0.3, y -0.25 to -0.35) for the right arm, and less toward the table's centre line. Leaning the
  hand back toward the robot (fingers pointing away and down) with its closing axis level raises that: 0.41 to 0.48 m
  at 55 degrees and 0.46 to 0.53 m at 66 degrees for x 0.24 to 0.36, y -0.33 to -0.05 (`reach_span.py`, IK only).
  An 11 inch lamp needs 0.40 m to get a 10.8 cm shade over its bulb.
- **The fingers are wide wedges.** In the tool frame a finger is 27 mm wide at the tool point, 40 mm wide 2 cm back and
  68 mm wide 5.5 cm back, where the 65 x 102 mm gripper body begins 7 cm back (`finger_outline.py`). A hand leaning
  more than about 30 degrees along a wall it pinches lays that wedge's lower edge nearly level, so a finger put inside
  a 7.6 cm opening cuts through the next wall. Checking mesh corners only (500 per link, as `armgeo.py` does) misses
  this, because the edge between two corners crosses the wall: use `dense.py`, which fills each convex piece.
- **At 66 degrees of lean the lower edge of each fingertip is level** (its first 13 mm), 12.5 mm below the tool point:
  a hand spanning a tapered part from outside then meets it along two 14 mm lines, which holds it against pitching.
- A pinch across a part that narrows upward by 13 degrees a side holds by friction (0.5 friction, 8 N a finger held a
  50 g shade through a 0.4 m lift and a 1 N press).
- A rotation matrix handed to a USD orient op must be right-handed: columns (along, down, out) of a wall panel are
  left-handed and gave garbage orientations with no error.
