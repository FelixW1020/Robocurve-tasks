"""Scoring, meter rules and geometry of the glucose-meter task, checked without the simulator.

    python -m pytest test_scoring.py -q        (needs yam_arena on the path, as on the evaluation instance)
"""
import math
import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import meterkit as K  # noqa: E402
import task as T  # noqa: E402

UPRIGHT = (0.0, 0.0, 0.0, 1.0)
DT = 0.05


def fresh() -> dict:
    T._clear()
    return dict(T._STATE)


def run(s, home, tip_in, seconds):
    for _ in range(round(seconds / DT)):
        T.advance(s, home, tip_in, DT)
    return s


# -- the scoring ladder ------------------------------------------------------------------------------------------------
def test_ladder():
    assert T.score_from("off", False, False, False, False, True, True) == 0.0
    assert T.score_from("ready", False, False, False, False, True, False) == 0.25
    assert T.score_from("count", False, False, False, False, False, False) == 0.5
    assert T.score_from("result", True, False, False, False, False, False) == 0.75
    assert T.score_from("result", True, False, False, False, True, True) == 1.0


def test_result_is_kept_but_full_marks_need_the_meter_down_and_the_cap_standing():
    assert T.score_from("off", True, False, False, False, True, True) == 1.0      # the strip taken out afterwards
    assert T.score_from("result", True, False, False, True, True, True) == 0.75    # the cap knocked over
    assert T.score_from("result", True, False, False, False, True, False) == 0.75  # still in the hand


def test_used_strip_or_a_dropped_meter_scores_zero():
    assert T.score_from("error", False, True, False, False, True, True) == 0.0
    assert T.score_from("result", True, False, True, False, False, False) == 0.0


# -- the meter's own behaviour -----------------------------------------------------------------------------------------
def test_normal_run():
    s = fresh()
    run(s, False, False, 1.0)
    assert s["mode"] == "off"
    run(s, True, False, 0.2)
    assert s["mode"] == "ready" and T.shows(s) == ("", True)
    run(s, True, True, 0.3)
    assert s["mode"] == "ready"                                    # not long enough to fill
    run(s, True, False, 0.2)
    run(s, True, True, 0.5)
    assert s["mode"] == "count" and s["used"]
    assert T.shows(s)[0] == "5"
    run(s, True, False, 4.0)
    assert s["mode"] == "count" and T.shows(s)[0] == "1"
    run(s, True, False, 1.0)
    assert s["mode"] == "result" and s["done"] and T.shows(s) == (T.RESULT, False)


def test_drop_touched_before_the_strip_is_home_gives_er1():
    s = fresh()
    run(s, False, True, 0.2)
    assert s["used"]
    run(s, True, False, 0.2)
    assert s["mode"] == "error" and s["error"] and T.shows(s)[0] == "Er1"
    run(s, True, True, 2.0)
    assert s["mode"] == "error" and not s["done"]


def test_a_brush_past_the_drop_does_not_use_the_strip():
    s = fresh()
    run(s, False, True, 0.05)
    run(s, False, False, 0.2)
    assert not s["used"]


def test_strip_pulled_out_during_the_countdown_loses_the_test():
    s = fresh()
    run(s, True, False, 0.1)
    run(s, True, True, 0.6)
    run(s, True, False, 2.0)
    run(s, False, False, 0.1)
    assert s["mode"] == "off" and not s["done"]
    run(s, True, False, 0.2)
    assert s["mode"] == "error"                                    # the same strip again: used


# -- the port ----------------------------------------------------------------------------------------------------------
def _strip_in(depth, side=0.0, lift=0.0, quat=UPRIGHT):
    """A strip's middle for its contact end this far inside the layout's meter."""
    end = np.array([T.MOUTH_X + depth, T.METER_XY[1] + side, T.TOP + 0.0005 + K.PORT_Z + lift])
    return end - K._rotation(quat)[:, 0] * K.STRIP_L / 2, quat


def test_seated_needs_full_depth():
    pos, quat = _strip_in(K.PORT_DEPTH)
    fit = K.port_fit(pos, quat, T.meter_start(), T.METER_QUAT)
    assert fit["depth"] == pytest.approx(K.PORT_DEPTH, abs=1e-9) and K.seated(fit)
    pos, quat = _strip_in(K.PORT_DEPTH - 0.003)
    assert not K.seated(K.port_fit(pos, quat, T.meter_start(), T.METER_QUAT))


def test_wrong_end_or_face_down_is_not_seated():
    flipped = (1.0, 0.0, 0.0, 0.0)                                 # turned over about its length: bars down
    pos, quat = _strip_in(K.PORT_DEPTH, quat=flipped)
    assert not K.seated(K.port_fit(pos, quat, T.meter_start(), T.METER_QUAT))
    turned = K.turn_z(math.pi)                                     # tip first
    tip_in = np.array([T.MOUTH_X + K.PORT_DEPTH, T.METER_XY[1], T.TOP + 0.0005 + K.PORT_Z])
    pos = tip_in - K._rotation(turned)[:, 0] * (-K.STRIP_L / 2)
    fit = K.port_fit(pos, turned, T.meter_start(), T.METER_QUAT)
    assert not fit["end_first"] and not K.seated(fit)


def test_port_pieces_leave_the_slot_and_funnel_open():
    """No port piece covers the strip's path: points along the slot's middle line are outside every piece."""
    def inside(p, centre, size, turn):
        q = np.asarray(p, float) - np.asarray(centre, float)
        if turn is not None:
            axis, ang = turn
            c, s = math.cos(-ang), math.sin(-ang)
            q = np.array([c * q[0] + s * q[2], q[1], -s * q[0] + c * q[2]]) if axis == "y" else \
                np.array([c * q[0] - s * q[1], s * q[0] + c * q[1], q[2]])
        return bool(np.all(np.abs(q) <= np.asarray(size) / 2 - 1e-9))

    pieces = K.port_pieces()
    x0 = -K.METER_L / 2
    for depth in np.linspace(0.0002, K.PORT_DEPTH - 0.0002, 23):
        for dz in (-0.0002, 0.0, 0.0002):
            for dy in (-K.STRIP_W / 2, 0.0, K.STRIP_W / 2):
                p = (x0 + depth, dy, K.PORT_Z + dz)
                hit = [n for n, c, sz, t in pieces if inside(p, c, sz, t)]
                assert not hit, (depth, dy, dz, hit)
    # the funnel's four faces are where they should be: just inside the opening is free, just behind a face is solid
    for frac in (0.1, 0.5, 0.9):
        x = x0 + frac * K.LEAD
        half_h = (K.MOUTH_H + frac * (K.SLOT_H - K.MOUTH_H)) / 2
        half_w = (K.MOUTH_W + frac * (K.SLOT_W - K.MOUTH_W)) / 2
        for p, solid in (((x, 0.0, K.PORT_Z + half_h - 0.0001), False), ((x, 0.0, K.PORT_Z + half_h + 0.0003), True),
                         ((x, 0.0, K.PORT_Z - half_h + 0.0001), False), ((x, 0.0, K.PORT_Z - half_h - 0.0003), True),
                         ((x, half_w - 0.0001, K.PORT_Z), False), ((x, half_w + 0.0003, K.PORT_Z), True),
                         ((x, -half_w + 0.0001, K.PORT_Z), False), ((x, -half_w - 0.0003, K.PORT_Z), True)):
            assert any(inside(p, c, sz, t) for n, c, sz, t in pieces) == solid, (frac, p, solid)
    # and the mouth is wider and taller than the slot
    assert K.MOUTH_W > K.SLOT_W > K.STRIP_W and K.MOUTH_H > K.SLOT_H > K.STRIP_T


def test_contact_stands_in_the_strips_way_and_can_be_lifted_clear():
    rest = K.roller_rest()
    floor = K.PORT_Z - K.SLOT_H / 2
    assert rest[2] - K.ROLL_R < floor + K.STRIP_T                  # at rest it dips below a strip's upper face
    assert rest[2] - K.ROLL_R + K.ROLL_TRAVEL > floor + K.STRIP_T  # and has the travel to ride over it
    assert K.ROLL_K * (K.ROLL_PRELOAD + K.ROLL_DIP) == pytest.approx(1.5, abs=0.01)   # N on a strip under it
    slide = 0.5 * K.METER_MASS * 9.81                              # N to slide the loose meter (friction 0.5)
    assert K.ROLL_K * K.ROLL_PRELOAD * 0.75 > slide                # the first lift alone already takes more


# -- the drop ----------------------------------------------------------------------------------------------------------
def test_in_drop():
    cap = T.cap_start()
    top = K.drop_top(cap, UPRIGHT)
    assert top[2] - cap[2] == pytest.approx(K.CAP_H)
    assert K.in_drop(top + [0.0, 0.0, 0.001], cap, UPRIGHT)
    assert K.in_drop(top + [K.DROP_R - 0.0005, 0.0, 0.0005], cap, UPRIGHT)
    assert not K.in_drop(top + [K.DROP_R + 0.0005, 0.0, 0.0005], cap, UPRIGHT)
    assert not K.in_drop(top + [0.0, 0.0, K.DROP_H + 0.0003], cap, UPRIGHT)
    assert not K.in_drop(top + [0.0, 0.0, -0.0005], cap, UPRIGHT)   # in the cap's side, below its top


# -- the scene ---------------------------------------------------------------------------------------------------------
def test_scene_loads_and_names_are_unique():
    names = [o.name for o in T.OBJECTS]
    assert len(names) == len(set(names))
    for o in T.OBJECTS:
        o._check()
    assert {T.METER, T.STRIP, T.CAP} <= set(names)


def test_strip_starts_level_in_the_slit_with_its_tip_out():
    ends = K.strip_ends(T.strip_start(), UPRIGHT)
    face = T.BLOCK_XY[0] - T.BLOCK[0] / 2
    assert ends["contact"][0] - face == pytest.approx(T.SLIT_DEPTH)
    assert face - ends["tip"][0] == pytest.approx(K.STRIP_L - T.SLIT_DEPTH)
    assert ends["tip"][2] - T.TOP == pytest.approx(T.SLIT_Z)
    assert T.SLIT_H > K.STRIP_T and T.SLIT_W > K.STRIP_W


def test_start_is_untested_and_laid():
    assert T.laid_down(T.meter_start(), T.METER_QUAT)
    fit = K.port_fit(T.strip_start(), UPRIGHT, T.meter_start(), T.METER_QUAT)
    assert not K.seated(fit) and fit["depth"] < 0
    assert not K.in_drop(K.strip_ends(T.strip_start(), UPRIGHT)["tip"], T.cap_start(), UPRIGHT)


def test_box_gap():
    lo, hi = (-0.05, -0.02, 0.0), (0.05, 0.02, 0.02)
    assert T.box_gap((0.0, 0.0, 0.01), (0, 0, 0), UPRIGHT, lo, hi) == 0.0
    assert T.box_gap((0.08, 0.0, 0.01), (0, 0, 0), UPRIGHT, lo, hi) == pytest.approx(0.03)


def test_display_characters():
    for text in ("Er1", T.RESULT, "5", "1"):
        assert all(ch in K.SEGMENTS for ch in text)
    assert set(K.digit_boxes(0.014, 0.0075, 0.0016)) == set("abcdefg")


def test_a_seated_strip_can_lie_as_far_out_of_line_as_the_slot_lets_it():
    import math

    play_up = math.degrees(math.atan((K.SLOT_H - K.STRIP_T) / K.SEAT))
    play_across = math.degrees(math.atan((K.SLOT_W - K.STRIP_W) / K.SEAT))
    assert max(play_up, play_across) < K.SKEW_MAX <= 10.0
