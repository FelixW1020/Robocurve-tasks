# Sanitary clamp joint: offline feasibility gate (19 Nov 2026)

**Passed.** Real-size parts (1 1/2 in ferrules, 50.5 mm flange; 1 1/2 in 90 degree clamp elbow, 0.44 lb; single-pin
clamp, about 0.5 lb) can be handled by the two arms, with one hand holding the loose part and gasket against the fixed
ferrule while the other puts the clamp on. What decided the layout:

- A level hand (fingers pointing forward or to the left for the right arm, to the right for the left arm) is reachable
  over the whole work area and rolls 0 to 180 degrees about its fingers (`reach_roll.out`). A right hand pointing
  toward the robot, or forward-and-right, is not. A hand-down pose is out of reach above about 16 cm beyond 35 cm from
  the arm's base (`reach_maps.out`).
- So the fixed ferrule faces **down** (the elbow and gasket must be held up; the gasket lies on the elbow by gravity),
  the left hand holds the elbow's level leg 70 mm below the joint, out of the clamp's way, and the right hand works
  level at the joint's height.
- The clamp's held half goes on sideways; the other half has to be swept round the back and is drawn shut by the wing
  nut; the wing nut is turned by a level hand rolling 180 degrees at a time (`plan_check.out`, `dry.py`).
- The gripper's fingers are wedges (11 mm half-width at the tip, 34 mm at the root; palm bar 102 x 65 mm, 70 to 90 mm
  behind the tool point: `g9.py`). The wing nut had to be a long-bodied one so the fingers clear the clamp's ring.
- Whole plan dry-run offline (`dry.py`): 2,670 steps, IK error under 0.1 mm, arms at least 22 mm apart.

Not checkable offline: every contact (the clamp hanging on one half, the sweep, the bolt going into the slot).
