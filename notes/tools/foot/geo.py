import math, sys
import numpy as np
sys.path.insert(0, ".")
import footkit as K
print("pieces: chair", len(K.chair_pieces()), "manikin", len(K.manikin_pieces()), "leg", len(K.leg_pieces()))
rest = K.rest_lift(); print("rest lift deg", round(math.degrees(rest), 2))
chair = np.zeros(3)
for side in (1.0,):
    knee = chair + K.knee_in_chair(side); hinge = chair + K.hinge_in_chair(side)
    def gap(lift_deg, plate_deg):
        return K.leg_plate_gap(knee, K.turn_y(math.radians(lift_deg)), hinge, K.plate_quat(side, plate_deg), side)
    print("hanging leg, plate up:", round(1000 * gap(0, K.PLATE_UP), 1), "mm")
    for lift in (0, 30, 40, 45, 48, 50, 52, 55):
        g = [gap(lift, p) for p in np.arange(0, 95.1, 2.5)]
        i = int(np.argmin(g))
        print(f"leg lifted {lift}: smallest gap over the plate's fall {1000 * min(g):6.1f} mm at plate {i * 2.5:.0f} deg; plate first touches at", next((p for p in np.arange(95, -0.1, -1) if gap(lift, p) <= 0.0005), None))
    m = K.foot_marks(knee, K.turn_y(rest), hinge, K.plate_quat(side, 0), side)
    print("at rest: heel", np.round(m["heel"], 3), "mid", np.round(m["mid"], 3), "low", round(m["low"], 4), K.over_plate(m["heel"]), K.over_plate(m["mid"]))
    print("gap at rest (plate down)", round(1000 * gap(math.degrees(rest), 0), 2))
    for lift in (0, 14, 50):
        q = K.turn_y(math.radians(lift))
        print("lift", lift, "toe", np.round(K.place(knee, q, (K.TOE_X, 0, K.SOLE)), 3), "heel back", np.round(K.place(knee, q, (K.HEEL_BACK, 0, K.SOLE)), 3), "knee_lift", round(math.degrees(K.knee_lift(q)), 1))
    print("plate_lift check", round(math.degrees(K.plate_lift(K.plate_quat(side, 95), side)), 1), round(math.degrees(K.plate_lift(K.plate_quat(-1.0, 40), -1.0)), 1))
    print("plate x range (chair)", K.PLATE_X - K.PLATE_D / 2, K.PLATE_X + K.PLATE_D / 2, "knee x", K.KNEE_X)
