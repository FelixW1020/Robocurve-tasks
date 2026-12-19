"""Demo for the sanitary clamp joint task, run in the yam_arena embodiment.

    python demo.py task.py out_dir [--window] [--max-steps 3000] [--no-record] [--mode full|nogasket|offgasket|low|nohold|loose|still]

1. The right hand takes the gasket off its peg by its rim, from above, and lays it on the upper face of the elbow in
   the rack.
2. The left hand takes the elbow by its bend, a finger above and a finger below, its pads along the tube. It lifts
   the elbow out of the rack, carries it under the outlet and raises it until the gasket is against the outlet's
   face, and holds it there, pushing up.
3. The right hand takes the open clamp off its stand by the half with the slotted lug, a finger above and a finger
   below the ring, carries it level to the right of the joint and slides that half onto the two flanges. It lets go.
   The left hand lets go of the bend, sinks, backs off, and props the elbow up from underneath with its shut
   fingers under the rim of the elbow's lower flange.
4. With its fingers shut and side by side the right hand reaches behind the joint and sweeps the other half of the
   clamp round the back of the joint toward the robot.
5. It takes the wing nut end on, by the tips of its wings, and stays in line with the bolt as it draws the swing
   half shut with the bolt held out past the other lug, then swings the bolt into the lug's slot.
6. In the same hold it turns the nut a quarter turn, then half a turn at a time, three times, letting go and turning
   back in between. Both hands move away.

Controls: ``--mode nogasket`` leaves the gasket on its peg. ``--mode offgasket`` lays the gasket 8 mm off the middle
of the elbow's face. ``--mode low`` holds the elbow 15 mm short of the outlet. ``--mode nohold`` lets go of the elbow
before the clamp goes on. ``--mode loose`` stops before the wing nut is turned. ``--mode still`` keeps both arms still.

Every target comes from the layout constants in the task file and the sizes in ``clampkit.py``. The only feedback is
the hands' own measured positions (the robot's proprioception), used to correct for sag. The demo never reads a
part's state.
"""
from __future__ import annotations

import argparse
