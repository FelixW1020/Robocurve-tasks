PASS (offline gate, 19 November 2026): the motion can be planned within the arms' reach; the importance case is thin and is the main risk.

# Calibrate a drone's compass by turning it: offline gate

Task: a sub-250 g folding camera drone, unfolded, stands on a pad. Pick it up, hold it level and turn it one full
turn, hold it vertically and turn it one full turn, without putting it down, then stand it back on its pad.

## 1. The procedure (read directly: the maker's user manual, PDF text extracted on the Mac)

DJI Mini 2 User Manual v1.0, 2020.11 (dl.djicdn.com/downloads/DJI_Mini_2/DJI_Mini_2_User_Manual-EN.pdf), page 48,
"Calibrating the Compass":

- When: "It is recommended to calibrate the compass in the following situations when flying outdoors: 1. Flying at a
  location further than 31 miles (50 km) away from the location the aircraft was last flown. 2. The aircraft has not
  been flown for more than 30 days. 3. A compass interference warning appears in DJI Fly and/or the aircraft status
  indicator blinks red and yellow alternatively."
- Steps: "1. Tap System Settings in DJI Fly, select Safety, then Calibrate, and follow the on-screen instructions. The
  aircraft status indicator is solid yellow, indicating calibration has started. 2. Hold the aircraft horizontally and
  rotate it 360°. The aircraft status indicator will turn solid green. 3. Hold the aircraft vertically and rotate it
  360° around a vertical axis. 4. If the aircraft status indicator blinks red, the calibration has failed."
- Unfolded, propellers on: the drone is powered, and "Make sure the gimbal protector is removed and all arms are
  unfolded before powering on the aircraft."
- Not in the manual: how far from level or vertical the drone may be, and which end is down in step 3. The task's
  20 degrees, and "either end up", are my choices.

## 2. The drone at full size

Same manual, specifications: "Takeoff Weight < 249 g"; "Folded: 138×81×58 mm"; "Unfolded: 159×203×56 mm"; "Unfolded
(with propellers): 245×289×56 mm". 249 g is under the arms' roughly 300 g.

Everything finer is an estimate from photographs (no drawing was found): fuselage 58 mm wide and 40 mm tall, where the
arms leave it, motors, legs, a 110 mm propeller. The model is built from boxes to the published length (138), height
(56) and width across the propellers (289, with the blades pointing out sideways).

Grasps, none touching a propeller, an arm, a leg or the camera:
- sides: from above, pads on the fuselage's 58 mm width at its middle;
- tail: from behind, pads on its top and bottom (40 mm), 20 mm in from the tail's end;
- middle: from one side, pads on top and bottom, or from above/below, pads on the sides.

## 3. The motion (offline: `dry_drone.py`, the demo's whole plan with the arms' real collision shapes)

Reach facts found first (`r1`..`r4` in the session's scratch folder):
- A hand pointing straight down turns about 230 degrees about the vertical (the last joint's 240), and only below
  about 21 cm (tool point above the table). Tilted hands turn 50 degrees or less. So the wrist of a straight-down hand
  is the only wide turner, and a full turn needs one exchange.
- A level left hand can point from straight ahead round to the right (0 to -90 degrees); the right hand mirrors it.

The plan (layout A; about 2,200 steps, 110 s; planned by the script itself from the layout):
1. Right hand, straight down, takes the sides and lifts to 13.5 cm.
2. Level turn: right wrist turns 200 degrees; left hand, level, takes the tail; right opens, rises 5.5 cm, turns
   back 180, comes down, takes the sides again; left lets go; right turns on 180 (380 in all), then back to where
   the left can reach the tail.
3. Left takes the tail, right lets go; left swings from level to straight down: the drone hangs nose down, its
   middle 15.5 cm up.
4. Upright turn: left wrist turns 200; right hand, level, takes the middle; left opens; right lowers the drone
   3.8 cm (the left hand cannot rise further); left turns back 180; right raises it; left closes; right lets go;
   left turns on 180.
5. Left swings back to level; right takes the sides from above; left lets go; right stands the drone on the pad.

Dry-run result, layout A: IK error under 0.4 mm except in one empty-hand retreat; least joint room 0.05 rad; arms at
least 19 mm apart; a hand not holding at least 19 mm from the drone; the drone's lowest point at least 39 mm above
the table while held; the task's own turn counter gives level turn done, upright turn done, score 1.0.

## 4. Scoring (from the measured motion; a video and a tape measure in real life)

- A turn counts over one unbroken hold (lowest point at least 2 cm above the table).
- Level turn: nose has pointed in all 36 ten-degree directions while the top was within 20 degrees of up.
- Upright turn, after it in the same hold: top has faced all 36 directions while the nose-to-tail line was within
  20 degrees of plumb.
- 0.25 level turn; 0.5 both; 0.75 both and the drone stands at rest at the end, never dropped; 1.0 also on its pad
  and let go.
- Shortcuts that score nothing: spinning it on the table (not held), turning a wrist back and forth (never all 36
  directions), tipping it (no directions gained), putting it down to change grip (the hold ends, the count restarts).
- The drone's status light is not modelled. In real life the light is the judge; the README says so.

## 5. Importance (the weak point)

- Read directly (faa.gov/node/54496, fetched with curl): "Drones by the Numbers (as of November 2025) 837,513* Total
  Drones Registered 453,635 Commercial Drone Registrations 371,334 Recreational Flyer Registrations ... 481,760
  Certificated Remote Pilots 1,226,168 TRUST Certificates Issued".
- Who does it: the pilot, by hand, at a new site, after a month's storage, or when the app asks.
- Why a robot would: I found no source for a robot doing this. The honest case is the skill, not the job: turning a
  free object through a full turn takes a hand-to-hand exchange in the air, twice, and a change of attitude
  between.
- Category: Other, like the accepted "Replace a drone's chipped propeller with the new one and tighten its prop nut".
  Not Impact on jobs (no worker count to cite) and not Societal (a reviewer closed bow rosin as "a specialist
  musician's task").
- Nearest board tasks: the accepted propeller task (fastening, on a drone that stays put); pending "Turn a
  self-centring steering wheel to full lock hand over hand" (a wheel on a fixed shaft: the hands walk round a part
  that cannot fall; here the part is free and is carried by whichever hand has it).

## Risks

- "Why would a robot do this" (importance), and "specialist".
- The grasp surfaces are estimates: a reviewer may ask for a measured drone.
- Six grasps and five releases in the air, open loop: the simulator has to hold a 249 g body in a two-pad grip
  through each.
