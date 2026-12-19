# Rebar-cap task: what the build found (18-19 Nov 2026)

- **A 4 in impalement cap can be held without an added grip.** Its top (101.6 mm) is wider than the gripper opens
  (93.9 mm), so it is taken by its neck (36 mm) near the mouth. A cap lying on its side rests on an edge of its top
  and its mouth rim with the neck 30 degrees from the table; a hand leaning 25 degrees takes the neck from above,
  and leaning on to 85 degrees turns the cap mouth-down under a level hand with the top over the fingers
  (`gate.py`: fingers 6.7 mm and gripper body 22.8 mm clear of the top, holding 12 mm from the mouth).
- **A level hand (85 degrees) reaches low enough** only for |y| up to about 0.15 on its own side: tool point down to
  0.04-0.10 m at x 0.28-0.36 (`reach1.py`, `gate2.py`). The straight retreat from under the top (9.5 cm back at seat
  height) has to be reachable too.
- **The hand's fingers sweep low on that retreat** (6.4 cm wide 5 cm back): anything standing more than about 8 cm
  tall within 5 cm of the bar's line and behind it gets hit. Layout B's second cap had to move for this
  (`dry_rebar.py` now reports "hand-caps still lying"). I had read a 0.4 mm clearance in the dry run as harmless.
- **An arm that carries a load does not push when its command stops at the target.** The sag correction had the
  command 13 mm above the tool point while carrying the 227 g cap. On the bar the cap's weight is off the hand, so a
  command "4 mm below the seat" was still 9 mm above the point of no load: the hand kept lifting. Push by sending the
  command (carry offset + push) below the target, ease back to the carry offset before opening, then zero the
  height offset once the hand is empty.
- **The loaded wrist droops** (the hand leaned 2-3 degrees more than commanded); the demo reads the gripper link's
  own rotation and leans its command back. The cap still turned about 5 degrees in the pinch; the bar straightens it.
- **Box fins with a flat step jammed; round ones do not.** A fin made of a ramp box and an edge box left a ledge
  that an off-centre bar's end caught. Fins made of two capsules (a lead-in and a straight edge) have no ledge.
- Arm stiffness seen here: about 170 N/m at the tool point (13 mm of sag under 2.2 N).
- OSHA pages refuse plain `curl` (919-byte answer) but WebFetch reads them; its summariser splits quotes over 125
  characters, so ask it yes/no whether an exact sentence is present.
