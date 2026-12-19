"""The wing nut's path over the left hand during entry and the sweep, and how far to the right a level right hand can point."""
import sys, math, os
import numpy as np
from g4 import F, A, D, UP, sols
sys.path.insert(0, "/Users/felixwang1020/wt-clamp/tasks/reassemble-a-sanitary-tri-clamp-joint")
import task as T
import demo as DM
K = T.K
p = DM.plan(T)
joint = p["joint"]; I = (0, 0, 0, 1.0)
rot = DM.level((0, -1, 0), p["elbow_roll"])
q = sols("left", p["elbow"]["seat"] - np.array([0, 0, T.TOP]), rot)[0]
arm = A.arm_points("left", q, 0.4)
hand = D.hand_points("left", q, 0.4)
pts = np.vstack([arm[n] for n in ("link3", "link4", "link5", "gripper")] + list(hand.values()))
rel = pts - np.array([joint[0], joint[1], joint[2]])
for n in ("link3", "link4", "link5", "gripper"):
    r = arm[n] - joint
    print(f"left {n}: x {1000*r[:,0].min():.0f}..{1000*r[:,0].max():.0f}  y {1000*r[:,1].min():.0f}..{1000*r[:,1].max():.0f}  z {1000*r[:,2].min():.0f}..{1000*r[:,2].max():.0f} (mm from the joint's middle)")
def nut_points(centre, open_deg, out_deg, turn):
    sp, sq = K.swing_pose(centre, I, open_deg); bp, bq = K.bolt_pose(sp, sq, out_deg); npos, nq = K.nut_pose(bp, bq, K.S_START, turn)
    a = K.piece_points(K.nut_pieces()) @ K._rotation(nq).T + npos
    b = K.piece_points(K.half_pieces("swing")) @ K._rotation(sq).T + sp
    return a, b
for turn, out in ((0.0, 90.0), (90.0, 40.0), (90.0, 90.0)):
    worst = (9, None)
    for dy in np.arange(-0.075, 0.001, 0.005):
        a, b = nut_points(joint + np.array([0, dy, 0]), 110.0, out, turn)
        d = float(np.sqrt(((a[:, None] - pts[None, ::2]) ** 2).sum(-1)).min())
        if d < worst[0]: worst = (d, f"entry {1000*dy:.0f}")
    for o in np.arange(110.0, 35.0, -3.0):
        a, b = nut_points(joint, o, out, turn)
        d = float(np.sqrt(((a[:, None] - pts[None, ::2]) ** 2).sum(-1)).min())
        if d < worst[0]: worst = (d, f"sweep, open {o:.0f}")
        d2 = float(np.sqrt(((b[:, None] - pts[None, ::2]) ** 2).sum(-1)).min())
        if d2 < worst[0]: worst = (d2, f"swing half, open {o:.0f}")
    print(f"wings turned {turn:.0f}, bolt out {out:.0f}: nearest the left arm {1000*worst[0]:.1f} mm ({worst[1]})")
# how far right can a level right hand point (fingers side by side), at the nut's place after the sweep
for az in (0, -5, -10, -15, -20, 30, 60, 90):
    a = np.array([math.cos(math.radians(az)), math.sin(math.radians(az)), 0.0])
    res = [len(sols("right", (joint - np.array([0, 0, T.TOP])) + np.array(off), DM.level(a, r), n=1)) for off in ((-0.07, 0.07, 0), (-0.09, 0.02, 0)) for r in (90.0, 0.0)]
    print(f"right hand level, pointing {az:+d} deg from x: reach at two places, rolled 90 and 0: {res}")
