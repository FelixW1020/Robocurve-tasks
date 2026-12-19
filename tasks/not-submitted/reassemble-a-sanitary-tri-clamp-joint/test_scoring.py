"""Offline checks of the sanitary clamp joint task: the parts' shapes and fits, the layouts, the demo's plan and the
scoring rule.

    python -m pytest -q test_scoring.py

No simulator is needed: ``clampkit`` and ``task`` reach Isaac Sim only when a scene is built.
"""
from __future__ import annotations

import importlib
import math
import os
import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import clampkit as K  # noqa: E402

I = (0.0, 0.0, 0.0, 1.0)


def load(lot: str):
    os.environ["CLAMP_LOT"] = lot
    import task

    return importlib.reload(task)


def world(pieces, pos, quat) -> np.ndarray:
    return K.piece_points(pieces) @ K._rotation(quat).T + np.asarray(pos, float)


# -- the parts ---------------------------------------------------------------------------------------------------------
def test_sizes_are_the_listed_ones():
    assert 2 * K.FLANGE_R == pytest.approx(0.0505) and 2 * K.TUBE_R == pytest.approx(0.0381)
    assert K.ELBOW_A == pytest.approx(0.06985) and K.ELBOW_R == pytest.approx(0.05715)
    assert 2 * K.CL_LIP == pytest.approx(0.0444) and 2 * K.CL_ROOT == pytest.approx(0.0536)
    assert K.WEB + 2 * K.BEAD_UP == pytest.approx(0.0048)
    assert K.ELBOW_MASS == pytest.approx(0.1996, abs=1e-4)
    assert 2 * K.HALF_MASS + K.BOLT_MASS + K.NUT_MASS == pytest.approx(0.24)


def test_the_elbow_ends_where_the_table_says():
    pts = K.piece_points(K.elbow_pieces())
    assert pts[:, 0].max() == pytest.approx(K.ELBOW_A, abs=1e-6)           # the far face, centre to face along x
    assert pts[:, 2].max() == pytest.approx(0.0, abs=1e-9)                 # the near face
    assert pts[:, 2].min() == pytest.approx(-(K.ELBOW_A + K.FLANGE_R), abs=1e-3)
    assert K.bend_point(math.pi / 2) == pytest.approx([K.ELBOW_R, 0.0, -K.ELBOW_A])


def test_the_bead_fits_the_groove_with_little_play():
    corner = BEAD_CORNER = K.BEAD_R + K.BEAD_R * (1 - math.cos(math.pi / K.SEG)) / 2
    inner = corner * math.cos(math.pi / K.SEG) - K.BEAD_HALF           # the bead's inner flank at the face, at its nearest
    outer = BEAD_CORNER + K.BEAD_HALF
    assert 0.0 < inner - K.LAND_IN < 0.0005 and 0.0 < K.LAND_OUT - outer < 0.0005
    assert K.GROOVE_D > K.BEAD_UP                                       # the flat part seats before the bead bottoms
    assert K.LAND_OUT < K.FLANGE_R - 0.001 and K.LAND_IN > K.GASKET_IN + 0.001


def test_a_tight_clamp_bears_on_the_flanges_backs_not_on_their_rims():
    assert K.flank(K.FLANGE_R) == pytest.approx(K.WEB / 2 + K.RIM_T)
    assert K.CL_ROOT - K.FLANGE_R > 0.001                               # the groove's bottom stays off the rims
    assert K.CL_LIP < K.FLANGE_R - 0.002                                # the lips reach in over the flanges' backs
    assert K.flank(K.CL_LIP) < K.CL_HALF - 0.003                        # ... and are solid there
    inward = K.GROOVE_PLAY / math.tan(K.TAPER)                          # how far in a half goes before its flanks bear
    assert 0.0005 < inward < K.CL_ROOT - K.FLANGE_R - 0.0003            # the groove's bottom still stays off the rims


def test_without_a_gasket_the_groove_bottoms_on_the_rims():
    """Metal to metal the pair is one gasket thinner, so the halves go in until the groove's bottom meets the rims."""
    drop = (K.WEB / 2 + K.GROOVE_PLAY) / math.tan(K.TAPER)              # how far in each half would go
    assert drop > K.CL_ROOT - K.FLANGE_R


def test_the_halves_meet_only_at_the_hinge_and_the_lugs():
    held, swing = K.piece_points(K.half_pieces("held")), K.piece_points(K.half_pieces("swing"))
    assert held[:, 1].max() < 0.0 < swing[:, 1].min()
    assert held[:, 0].max() == pytest.approx(K.HINGE_R + 0.004) and swing[:, 0].min() == pytest.approx(-K.LUG_OUT)


@pytest.mark.parametrize("deg", [0.0, 30.0, 90.0, 110.0])
def test_swing_and_bolt_poses_round_trip(deg):
    hp, hq = np.array([0.3, 0.02, 0.9]), K.turn_z(0.4)
    sp, sq = K.swing_pose(hp, hq, deg)
    assert K.swing_open(hq, sq) == pytest.approx(deg, abs=1e-6)
    pin = K.place(hp, hq, (K.HINGE_R, 0.0, 0.0))
    assert K.place(sp, sq, (K.HINGE_R, 0.0, 0.0)) == pytest.approx(pin, abs=1e-9)      # the pin stays put
    for out in (0.0, 45.0, 90.0):
        bp, bq = K.bolt_pose(sp, sq, out)
        assert K.bolt_out(sq, bq) == pytest.approx(out, abs=1e-6)
        npos, nq = K.nut_pose(bp, bq, K.S_START, -70.0)
        assert K.nut_along(bp, bq, npos) == pytest.approx(K.S_START) and K.nut_turn(bq, nq) == pytest.approx(-70.0)


def test_the_shut_bolt_lies_in_the_slot_and_the_nut_bears_on_the_lug():
    bp, bq = K.bolt_pose(np.zeros(3), I, 0.0)
    assert K._rotation(bq)[:, 0] == pytest.approx([0.0, -1.0, 0.0], abs=1e-9)
    assert K.seat_distance(np.zeros(3), I, bp) == pytest.approx(K.SEAT_S)
    assert -K.TINE_OUT < K.PIVOT[0] - K.BOLT_R and K.PIVOT[0] + K.BOLT_R < -K.SLOT_IN       # between the slot's ends
    assert K.BOLT_R < K.SLOT_HALF < K.NUT_R                                                # the bolt passes, the nut does not


def test_the_backed_off_nut_swings_past_the_lugs_corner_and_a_snug_one_cannot():
    corner = math.hypot(-K.TINE_OUT - K.PIVOT[0], K.SEAT_Y - K.PIVOT[1])    # the tines' outer corner from the pivot
    assert K.S_START - corner > 0.0005
    assert K.SEAT_S < corner


def test_the_wings_turn_clear_of_the_ring():
    """With the bolt shut, the wings (and a fingertip outside them) go round without meeting the ring."""
    for s in (K.SEAT_S, K.S_START):
        y = K.PIVOT[1] - (s + K.WING_X)                                   # the wings' end nearest the ring
        reach = K.WING_TIP + 0.012                                        # a wing's tip plus a fingertip
        assert math.hypot(K.PIVOT[0] + reach, y) > K.CL_OUT + 0.002


def test_thread_counts_turns_and_stops_a_turn_past_bearing():
    m = {"turns": 0.0, "phi": None, "target": K.S_START, "along": K.S_START, "past": 0.0}
    along = K.S_START
    for step in range(1, 41):                                             # one turn tighter, 9 degrees a step, running free
        target = K.thread_step(m, (-9.0 * step + 180.0) % 360.0 - 180.0, along)
        along = target
    assert m["turns"] == pytest.approx(1.0, abs=0.03) and along == pytest.approx(K.S_START - K.PITCH, abs=5e-5)
    held_up = along
    for step in range(41, 201):                                           # four more turns against a stop
        target = K.thread_step(m, (-9.0 * step + 180.0) % 360.0 - 180.0, held_up)
    assert m["past"] == pytest.approx(K.PRELOAD_MAX) and target == pytest.approx(held_up - K.PRELOAD_MAX * K.PITCH)
    for step in range(201, 261):                                          # backing off: the draw eases at once
        target = K.thread_step(m, (9.0 * (step - 200) - 9.0 * 200 + 180.0) % 360.0 - 180.0, held_up)
    assert target > held_up


def test_a_pin_holds_until_it_is_forced_and_then_slips():
    assert K.pin_step(40.0, 41.5) == 40.0 and K.pin_step(40.0, 38.2) == 40.0
    assert K.pin_step(40.0, 45.0) == pytest.approx(45.0 - K.SLIP) and K.pin_step(40.0, 30.0) == pytest.approx(30.0 + K.SLIP)


def test_joint_fit_tells_made_up_from_not():
    op = np.array([0.3, 0.02, 1.0])
    made = K.joint_fit(op, I, op - [0, 0, K.WEB / 2], I, op - [0, 0, K.WEB], I)
    assert all(abs(v) < 1e-9 for v in made.values())
    low = K.joint_fit(op, I, op - [0, 0, K.WEB / 2 + 0.015], I, op - [0, 0, K.WEB + 0.015], I)
    assert low["elbow_gap"] == pytest.approx(0.015) and low["gasket_gap"] == pytest.approx(0.015)
    bare = K.joint_fit(op, I, op + [0.2, 0.0, -0.1], I, op, I)             # no gasket between: the faces meet
    assert bare["elbow_gap"] == pytest.approx(-K.WEB) and bare["gasket_off"] == pytest.approx(0.2)


def test_ring_fit_is_zero_on_the_joint():
    op = np.array([0.3, 0.02, 1.0])
    on = K.ring_fit(op - [0, 0, K.WEB / 2], I, op, I)
    assert on == {"off": pytest.approx(0.0), "up": pytest.approx(0.0), "tilt": pytest.approx(0.0)}
    assert K.ring_fit(op - [0.003, 0, K.WEB / 2 - 0.004], I, op, I)["up"] == pytest.approx(0.004)


# -- the layouts -------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("lot", ["A", "B"])
def test_layout_objects(lot):
    from yam_arena import task_file

    T = load(lot)
    tf = task_file.load(HERE / "task.py")
    names = [o.name for o in tf.objects]
    assert len(names) == len(set(names)) == 13
    assert T.INSTRUCTION == "The line has been cleaned. Put the joint back together."
    for o in tf.objects:
        assert -0.05 < o.pos[0] < 0.75 and abs(o.pos[1]) < 0.6


@pytest.mark.parametrize("lot", ["A", "B"])
def test_the_parts_start_where_they_can_lie(lot):
    T = load(lot)
    cs = T.clamp_start()
    cx, cy = T.LAYOUT["clamp"]
    top = T.TOP + T.STAND_TOP
    lo = np.array([cx + T.STAND_AT[0] - T.STAND[0] / 2, cy + T.STAND_AT[1] - T.STAND[1] / 2])
    hi = lo + np.array(T.STAND)
    over = lambda p: bool(lo[0] <= p[0] <= hi[0] and lo[1] <= p[1] <= hi[1])   # noqa: E731
    for name, pieces in ((T.HELD, K.half_pieces("held")), (T.SWING, K.half_pieces("swing")), (T.BOLT, K.bolt_pieces()), (T.NUT, K.nut_pieces())):
        pts = world(pieces, *cs[name])
        on = np.array([over(p) for p in pts])
        assert pts[on, 2].min() >= top + 0.0004 if on.any() else True       # nothing starts inside the stand
    held = world(K.half_pieces("held"), *cs[T.HELD])
    swing = world(K.half_pieces("swing"), *cs[T.SWING])
    assert held[:, 2].min() == pytest.approx(top + T.REST) and swing[:, 2].min() == pytest.approx(top + T.REST)
    mid = cs[T.HELD][0] + np.array([0.0, -K.CL_OUT, 0.0])                   # where the hand takes the held half
    assert not over(mid) and mid[1] < lo[1] - 0.015                         # ... overhangs the stand
    # the gasket lies on its peg with its lower bead round the peg's top
    assert T.PEG_R > K.GASKET_IN + 0.001 and T.PEG_R < K.BEAD_R - K.BEAD_HALF
    # the elbow hangs level in its rack: the flange's back on the prongs, the lower flange's rim on the block
    assert K.TUBE_R < T.PRONG_IN < K.FLANGE_R - 0.002
    assert T.PRONG_TOP == pytest.approx(T.ELBOW_FACE - K.RIM_T - (K.FLANGE_R - T.PRONG_IN) * math.tan(K.TAPER))
    assert T.REST_TOP == pytest.approx(T.ELBOW_FACE - K.ELBOW_A - K.FLANGE_R)
    assert T.PRONG_X + T.PRONG[0] / 2 < K.ELBOW_COM[0] < K.ELBOW_A        # its weight falls between the prongs and the block


@pytest.mark.parametrize("lot", ["A", "B"])
def test_layout_keeps_the_parts_apart(lot):
    T = load(lot)
    op, _ = T.outlet_pose()
    ep, _ = T.elbow_start()
    gp, _ = T.gasket_start()
    cs = T.clamp_start()
    assert op[2] - T.TOP == pytest.approx(T.FACE) and T.FACE == pytest.approx(T.ZC + K.WEB / 2)
    assert ep[2] + K.WEB + 2 * K.BEAD_UP < op[2] - 0.05                     # the elbow in its rack is well below the outlet
    clamp = np.vstack([world(K.half_pieces("held"), *cs[T.HELD]), world(K.half_pieces("swing"), *cs[T.SWING]), world(K.nut_pieces(), *cs[T.NUT])])
    elbow = world(K.elbow_pieces(), ep, I)
    assert np.sqrt(((clamp[:, None, :2] - elbow[None, :, :2]) ** 2).sum(-1)).min() > 0.02
    assert np.linalg.norm(gp[:2] - ep[:2]) > 0.09 and np.linalg.norm(np.asarray(T.LAYOUT["joint"]) - ep[:2]) > 0.11
    post = np.array([op[0] + T.POST, op[1]])
    assert clamp[:, 0].max() < post[0] - 0.07 - 0.005                       # the clamp's stand is in front of the post's foot


def test_the_two_layouts_differ():
    a, b = load("A").LAYOUT, load("B").LAYOUT
    assert all(np.linalg.norm(np.subtract(a[k], b[k])) >= 0.008 for k in a)


# -- the scoring rule --------------------------------------------------------------------------------------------------
def test_score_ladder():
    T = load("A")
    f = T.score_from
    assert f(False, True, True, True, True, True) == 0.0
    assert f(True, False, True, True, True, True) == 0.25
    assert f(True, True, False, True, True, True) == 0.5
    assert f(True, True, True, False, True, True) == 0.75
    assert f(True, True, True, True, False, True) == 0.75
    assert f(True, True, True, True, True, False) == 0.75
    assert f(True, True, True, True, True, True) == 1.0


def test_made_up_bounds():
    T = load("A")
    ok = {"gasket_off": 0.0, "gasket_gap": 0.0, "gasket_tilt": 0.0, "elbow_off": 0.0, "elbow_gap": 0.0, "elbow_tilt": 0.0}
    assert T.made_up(ok)
    for key, bad in (("gasket_off", T.ON_AXIS + 1e-4), ("gasket_gap", T.FACE_GAP + 1e-4), ("gasket_tilt", T.SQUARE + 0.1),
                     ("elbow_off", T.ON_AXIS + 1e-4), ("elbow_gap", T.FACE_GAP + 1e-4), ("elbow_gap", -K.WEB), ("elbow_tilt", T.SQUARE + 0.1)):
        assert not T.made_up({**ok, key: bad}), key
    assert T.ON_AXIS < K.BEAD_HALF                                           # a gasket out of its groove is not "centred"
    assert T.FACE_GAP < K.BEAD_UP                                            # ... and one riding on its bead is not "on the face"


def test_clamp_round_bounds():
    T = load("A")
    on = {"off": 0.0, "up": 0.0, "tilt": 0.0}
    assert T.clamp_round(on, on, 0.0) and T.clamp_round(on, on, T.SHUT)
    assert not T.clamp_round(on, on, T.SHUT + 0.1)
    assert not T.clamp_round({**on, "off": T.RING_OFF + 1e-4}, on, 0.0) and not T.clamp_round(on, {**on, "up": T.RING_UP + 1e-4}, 0.0)
    assert not T.clamp_round({**on, "tilt": T.RING_TILT + 0.1}, on, 0.0)
    # a clamp shut on the outlet's flange alone, with the elbow missing, rides a gasket's thickness or more off
    assert K.WEB / 2 + K.RIM_T / 2 > T.RING_UP


def test_caught_and_tight_bounds():
    T = load("A")
    assert T.bolt_caught(0.0, K.S_START, K.SEAT_S) and T.bolt_caught(T.BOLT_IN, K.SEAT_S, K.SEAT_S)
    assert not T.bolt_caught(T.BOLT_IN + 0.1, K.S_START, K.SEAT_S)
    assert not T.bolt_caught(0.0, K.SEAT_S - T.NUT_BEHIND - 1e-4, K.SEAT_S)
    assert T.nut_tight(K.SEAT_S, K.SEAT_S, T.PAST) and not T.nut_tight(K.SEAT_S, K.SEAT_S, T.PAST - 0.01)
    assert not T.nut_tight(K.SEAT_S + T.BEARING + 1e-4, K.SEAT_S, 1.0)
    assert not T.nut_tight(K.S_START, K.SEAT_S, 0.0)                         # the nut as it starts is not tight


def test_score_text_matches_the_numbers():
    T = load("A")
    doc = " ".join(T.score.__doc__.split())
    for text in ("within 1 mm", "within 1.5 mm of the outlet's axis", "within 3 degrees", "within 2 mm of the joint's axis",
                 "within 1.5 mm of the gasket's", "within 4 degrees", "4 degrees of shut", "within 5 degrees", "within 0.4 mm",
                 "a quarter turn", "at least 3 cm", "half second", "more than 2 mm", "more than 3 degrees"):
        assert text in doc, text
    assert (T.FACE_GAP, T.ON_AXIS, T.SQUARE, T.RING_OFF, T.RING_UP, T.RING_TILT, T.SHUT, T.BOLT_IN, T.BEARING, T.PAST, T.CLEAR,
            T.REST_S, T.REST_MOVE, T.REST_TURN) == (0.001, 0.0015, 3.0, 0.002, 0.0015, 4.0, 4.0, 5.0, 0.0004, 0.25, 0.03, 0.5, 0.002, 3.0)


def test_rest_is_judged_from_places():
    T = load("A")
    still = [[(np.zeros(3), np.array(I))] for _ in range(11)]
    assert T.at_rest(still) and not T.at_rest(still[:10])
    moved = [[(np.array([0.0, 0.0, 0.0001 * k]), np.array(I))] for k in range(11)]
    assert T.at_rest(moved)
    far = [[(np.array([0.0, 0.0, 0.0003 * k]), np.array(I))] for k in range(11)]
    assert not T.at_rest(far)
    turned = [[(np.zeros(3), np.array(K.turn_z(math.radians(0.5 * k))))] for k in range(11)]
    assert not T.at_rest(turned)


# -- the demo's plan ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("lot", ["A", "B"])
def test_demo_plan(lot):
    T = load(lot)
    import demo as D

    D = importlib.reload(D)
    p = D.plan(T)
    op, _ = T.outlet_pose()
    joint = p["joint"]
    assert joint == pytest.approx(op - [0, 0, K.WEB / 2])
    # the gasket is pinched with its rim on the pads, the fingertips' ends beside the peg and beside the flange
    g = p["gasket"]
    assert g["take"][2] - D.PAD_TIP > T.TOP + 0.02 and g["on"][2] - D.PAD_TIP > T.TOP + T.ELBOW_FACE - K.RIM_T - 0.002
    # the left hand holds the elbow's leg on its centre line, clear of the rack's block and prongs
    e = p["elbow"]
    hold = e["take"] - (np.array([*T.LAYOUT["elbow"], T.TOP + T.ELBOW_FACE]))
    t = math.acos(1.0 - D.HOLD_X / K.ELBOW_R)
    assert hold == pytest.approx(K.bend_point(t))
    tangent = np.array([math.sin(t), 0.0, -math.cos(t)])                    # the tube's direction where it is held
    rot = p["elbow_rot"]
    assert abs(float(rot[:, 0] @ tangent)) < 1e-9 and 0.0 <= p["elbow_roll"] <= 180.0     # the pads lie along it
    assert D.HOLD_X + 0.023 < K.ELBOW_A - K.NECK_Z and D.HOLD_X - 0.016 > T.PRONG_X + T.PRONG[0] / 2   # clear of the lower flange
    settle = np.array([D.E_SETTLE[0], D.E_SETTLE[1], 0.0])
    assert e["seat"] - e["take"] == pytest.approx(op - [0, 0, K.WEB] - np.array([*T.LAYOUT["elbow"], T.TOP + T.ELBOW_FACE]) + settle)
    # the right hand's fingertips on the held half end short of the tube
    assert D.GRIP_R - D.PAD_TIP > K.TUBE_R + 0.003 and D.GRIP_R < K.CL_OUT + 0.003
    assert p["clamp"]["seat"] == pytest.approx(joint + [0, -D.GRIP_R, 0])
    # the nut is turned far enough: a quarter turn in the first hold, then half turns
    assert (90.0 + D.BITES * D.BITE_DEG) / 360.0 >= K.BACK_OFF + T.PAST + 0.2
    # the right hand never has to point right of straight ahead: the bolt's swing out plus the clamp's opening stays under 90
    assert T.OUT0 + D.SWEPT <= D.POINT_MAX <= 88.0 and D.OUT_HIGH + 0.0 <= D.POINT_MAX


@pytest.mark.parametrize("mode", ["nogasket", "offgasket", "low", "nohold", "loose"])
def test_control_plans_differ_only_where_they_should(mode):
    T = load("A")
    import demo as D

    D = importlib.reload(D)
    full, ctl = D.plan(T), D.plan(T, mode)
    assert ctl["clamp"]["seat"] == pytest.approx(full["clamp"]["seat"])
    assert (np.linalg.norm(ctl["gasket"]["on"] - full["gasket"]["on"]) > 0.005) == (mode == "offgasket")
    assert (np.linalg.norm(ctl["elbow"]["seat"] - full["elbow"]["seat"]) > 0.01) == (mode == "low")
