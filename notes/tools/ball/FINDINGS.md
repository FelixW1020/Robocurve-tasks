# Dead-tennis-ball task: what the build found (18-19 November 2026)

- **PhysX bounces are accurate enough at 240 Hz.** A sphere with a material restitution and
  `restitution_combine_mode="max"` came back within 1% of bounce squared times the drop for drops of 15 to 45 cm onto
  the station table (`probe.py`, `probe_results.jsonl`). No CCD was needed; `env_cfg.sim.physx` does not exist in this
  Isaac Lab, so a scene-level CCD switch has to be found elsewhere if it is ever wanted.
- **A ball can be caught at the top of its bounce.** The fingers move at up to 0.146 m/s (stiffness 5000, damping 100),
  so closing 11 mm a side takes about 0.1 s. A ball dropped 35 cm is within 5 mm of its top for about 60 ms. Sending the
  close command 8 control steps after the open command caught every good ball in every run (finger gap read 65.5 mm
  on a 66 mm ball, 50.0 mm on nothing).
- **A level hand can wait round a fall line.** With the approach axis level and the closing axis level, a 66 mm ball
  falls between pads 88 mm apart; the gripper body starts 7 cm behind the tool point, 3.8 cm clear of the ball.
- **Where the left hand can be level.** Level and pointing to the robot's right, the left arm has 27 to 40 degrees of
  joint room for y of -0.04 and below, 3 to 5 degrees at y +0.12, and no solution at y +0.20 (`leftmap.py`). Leaning 30
  to 45 degrees it has 26 to 47 degrees of room out to y +0.20. So a catch has to happen right of the centre line, and
  the hand has to lean when it moves back to its own side.
- **Keep each arm on its own side.** A first layout with the tray on the centre line put the right hand's reach to the
  tray within 1 to 40 mm of the waiting left arm wherever the left arm waited (`waitscan.py`). Tray on the right, catch
  just right of centre, box on the left gave 73 mm or more between the arms throughout (`dry.py`).
- **A hand leaning 45 degrees into a 9 cm deep box hits its rim** with the gripper body; 30 degrees and letting go 4.5 cm
  above the floor cleared it.
- **Two balls in one box:** put them side by side across the fingers' closing axis, or the second hold's finger lands
  on the first ball (4 mm overlap at 7.4 cm spacing).
- **Top-down reach at (0.28, -0.08):** tool point 0.20 m; leaning back 66 degrees: 0.48 m (`topdown.py`).
- **Dry runs pay.** `dry.py` plays the demo's generator with the script's own IK and the arms' collision shapes and
  reports IK error, joint room and arm clearance per phase; the first simulator run then reached full score.
- A flat ball let go by the gripper came to rest 3 to 6 mm from the drop spot in the simulator.
- The foreground shell limit is about 3 minutes here: sleep in pieces of 150 s or less.
