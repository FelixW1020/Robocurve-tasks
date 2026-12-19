"""Dry run (no simulator): the demo's arm paths through the URDF kinematics, with idealised objects fed to the
task's record: the forearm follows the left hand's roll while it is gripped (and springs back at once when let go),
the scanner rides rigidly in the right hand while gripped."""
import math, os, sys
import numpy as np
TASK = sys.argv[1]
mode = sys.argv[2] if len(sys.argv) > 2 else "scan"
every = int(sys.argv[3]) if len(sys.argv) > 3 else 20
sys.path.insert(0, TASK)
os.chdir(TASK)
from yam_arena import ik, station, task_file
loaded = task_file.load(os.path.join(TASK, "task.py"))
import task as T, demo as D, bandkit as K
L, R = D.Hand("left", station.BASES["left"]), D.Hand("right", station.BASES["right"])
gen = D.script(T, L, R, mode)
take, rest, aim = D.points(T)
lying = K._rotation(T.LYING)
s = T._STATE; T._clear()
scan_pos = np.array(T.SCANNER_POS, float); held_scan = False; held_arm = False; turn = 0.0
step = 0; flags = []; prev = {"left": L.q.copy(), "right": R.q.copy()}; rooms = {"left": 9, "right": 9}
def grip_of(h):
    return {"tcp": h.pos.copy(), "rot": h.rot.copy(), "gap": h.grip * D.FULL_OPEN}
while True:
    try:
        next(gen)
    except StopIteration:
        break
    step += 1
    for h in (L, R):
        p, r = ik.tcp_pose(h.q, h.base)
        miss = 1000 * float(np.linalg.norm(p - h.pos))
        ang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(r.T @ h.rot) - 1) / 2))))
        jump = float(np.abs(h.q - prev[h.name]).max()); prev[h.name] = h.q.copy()
        rooms[h.name] = min(rooms[h.name], float(np.minimum(h.q - ik.LOWER, ik.UPPER - h.q).min()))
        if miss > 1.0 or ang > 1.0 or jump > 0.15:
            flags.append((step, h.name, round(miss, 1), round(ang, 1), round(jump, 2)))
    # idealised objects
    near_take = np.linalg.norm(L.pos - take) < 0.004
    held_arm = near_take and L.grip * D.FULL_OPEN < 0.020
    last_turn = turn
    if held_arm:
        Rrel = L.rot @ D.FLAT.T                      # rotation about +y taking FLAT to the hand's pose
        turn = math.atan2(Rrel[0, 2], Rrel[0, 0])
    else:
        turn = 0.0                                   # limp: back at once
    gap_r = R.grip * D.FULL_OPEN
    if not held_scan and np.linalg.norm(R.pos - rest) < 0.004 and gap_r < 0.036:
        held_scan = True
    if held_scan and gap_r > 0.045:
        held_scan = False; scan_pos = R.pos - lying @ np.array(K.GRIP)
    if held_scan:
        scan_pos = R.pos - lying @ np.array(K.GRIP)
    trigger = -K.TRIGGER_TRAVEL if held_scan else 0.0
    boxes = K.scanner_boxes(scan_pos, T.LYING)
    low = np.vstack([K.box_corners(b) for b in boxes]).min(0)
    rate = (turn - last_turn) * T.CONTROL_HZ
    T.advance(s, turn, rate, trigger, scan_pos, T.LYING, low, np.zeros(6), [grip_of(L), grip_of(R)])
    if step % every == 0:
        r = T.report()
        print(f"{step:4d} L {np.round(L.pos - [0, 0, T.TOP], 3)} g{L.grip:.2f} | R {np.round(R.pos - [0, 0, T.TOP], 3)} g{R.grip:.2f} | turn {r['turn_deg']:5.1f} "
              f"live {int(r['session_live'])} why {r['why_not']} view {r['view']} read {r['read']} down {r['scanner_down']} laid {r['arm_laid']} score {r['score']}")
for _ in range(30):                                  # settle
    T.advance(s, 0.0 if not held_arm else turn, 0.0, -K.TRIGGER_TRAVEL if held_scan else 0.0, scan_pos, T.LYING, low, np.zeros(6), [grip_of(L), grip_of(R)])
runs = []
for f in flags:
    if runs and runs[-1][1] == f[1] and f[0] - runs[-1][2] <= 1:
        runs[-1][2] = f[0]; runs[-1][3] = max(runs[-1][3], f[2]); runs[-1][4] = max(runs[-1][4], f[3]); runs[-1][5] = max(runs[-1][5], f[4])
    else:
        runs.append([f[0], f[1], f[0], f[2], f[3], f[4]])
for r in runs:
    print(f"FLAG {r[1]} steps {r[0]}-{r[2]}: miss up to {r[3]} mm, {r[4]} deg, joint jump {r[5]} rad")
print("mode", mode, "lot", T.LOT, "steps", step, "rooms", {k: round(v, 2) for k, v in rooms.items()}, "worst_ik", {h.name: (round(h.worst_mm, 2), round(h.worst_deg, 2)) for h in (L, R)})
print("END", T.report())
print("points: take", np.round(take - [0, 0, T.TOP], 4), "rest", np.round(rest - [0, 0, T.TOP], 4), "aim", np.round(aim - [0, 0, T.TOP], 4))
