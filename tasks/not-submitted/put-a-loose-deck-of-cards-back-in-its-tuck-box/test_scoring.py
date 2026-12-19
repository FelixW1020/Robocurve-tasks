"""Offline checks of the scoring rule and the box's geometry (no simulator needed).

    python -m pytest -q test_scoring.py
"""
import json
import math
import pathlib

import numpy as np
import pytest

import task as T
import tuckkit as K

HERE = pathlib.Path(__file__).resolve().parent
BOX_R, BOX_P = np.eye(3), np.array([T.BOX_XY[0], T.BOX_XY[1], T.TABLE])


def pile(dx=0.0, dy=0.0, turn=0.0, at=None, n=T.COUNT):
    """n cards in a pile at ``at`` (default: where the layout has it), each offset by up to dx, dy, turn."""
    at = np.array(at if at is not None else T.PILE_XY, float)
    rng = np.random.RandomState(1)
    out = {}
    for k in range(n):
        o = rng.uniform(-1, 1, 3) * [dx, dy, turn]
        out[T.CARDS[k]] = (np.array([at[0] + o[0], at[1] + o[1], T.TOP + (k + 0.5) * K.CARD_T]),
                           K.yaw_quat(-math.pi / 2 + math.radians(o[2])))
    return out


def boxed(n=T.COUNT, back=0.0):
    """n cards squared inside the box, their rear ends ``back`` short of where they stop against its bottom end."""
    x = T.BOX_XY[0] + K.IN_L - K.CARD_L / 2 - back
    return {T.CARDS[k]: (np.array([x, T.BOX_XY[1], T.TABLE + K.WALL + (k + 0.5) * K.CARD_T]), K.yaw_quat(-math.pi / 2))
            for k in range(n)}


# -- the layout ----------------------------------------------------------------------------------------------------------
def test_deck_is_52_real_cards():
    assert T.COUNT == 52 and len(T.CARDS) == 52
    assert K.CARD_W == pytest.approx(0.0635) and K.CARD_L == pytest.approx(0.0889)
    assert 52 * K.CARD_T == pytest.approx(0.01508, abs=2e-4)          # a measured deck: 15.15 mm


def test_start_pile_is_loose_and_wider_than_the_mouth():
    cards = {n: T.card_start(k) for k, n in enumerate(T.CARDS)}
    s = T.sort_cards(cards, BOX_R, BOX_P)
    assert s["inside"] == 0 and s["flat"] == 52
    assert s["width"] > K.IN_W + 0.004                                # wider than the box's mouth: cards have to be brought into line
    assert T.score_from(s["inside"], False, False, 0.0, True, True) == 0.0


def test_start_offsets_are_fixed_numbers():
    a, b = T._offsets(), T._offsets()
    assert np.array_equal(a, b) and len(a) == 52
    assert np.abs(a[:, 0]).max() <= T.SPREAD[0] and np.abs(a[:, 1]).max() <= T.SPREAD[1]


def test_pile_rests_on_the_strip_and_the_box_is_beyond_it():
    lo = min(T.card_start(k)[0][0] for k in range(52)) - K.CARD_L / 2
    hi = max(T.card_start(k)[0][0] for k in range(52)) + K.CARD_L / 2
    assert T.STRIP_X[0] < lo and hi < T.STRIP_X[1]
    assert T.STRIP_W < K.CARD_W - 0.02                                # fingers reach the pile's sides down to its bottom card
    flap_tip = T.BOX_XY[0] - K.FLAP_L - K.TONGUE_L * math.cos(math.radians(K.CREASES["tongue"]["start"]))
    assert flap_tip > T.STRIP_X[1]                                    # the open flap lies clear of the strip's end


def test_strip_is_higher_than_the_box_floor_and_lower_than_its_ceiling_allows():
    assert T.STRIP_T > K.WALL + 0.002                                 # the deck comes down into the box: no lip to climb
    assert T.STRIP_T + 52 * K.CARD_T < K.WALL + K.IN_H - 0.001        # ... and its top passes under the front panel


# -- the box ------------------------------------------------------------------------------------------------------------
def test_box_sizes_follow_from_the_makers():
    assert (K.BOX_L, K.BOX_W, K.BOX_H) == pytest.approx((3.6 * 0.0254, 2.6 * 0.0254, 0.91 * 0.0254), abs=2e-5)
    assert K.BOX_T == pytest.approx(0.016 * 0.0254, abs=1e-5)
    assert K.IN_W - K.CARD_W == pytest.approx(0.0017, abs=2e-4)       # 0.85 mm a side
    assert K.IN_L > K.CARD_L and K.IN_H > 52 * K.CARD_T


def test_closed_flap_stands_in_the_mouth_with_its_tongue_under_the_front_panel():
    f = {"flap": 90.0, "tongue": 90.0}
    R, p = K.box_fk(f)["flap"]
    end = p + R @ np.array([-K.FLAP_L, 0.0, 0.0])
    assert end[0] == pytest.approx(0.0, abs=1e-6) and end[2] < K.WALL + K.IN_H
    tip = K.tongue_tip(f)
    assert tip[0] == pytest.approx(K.TONGUE_L, abs=1e-6)
    assert K.in_box([tip])[0] == 0.0
    assert tip[2] + K.BOX_T / 2 < K.WALL + K.IN_H                     # the tongue's top face clears the front panel
    assert tip[2] - K.BOX_T / 2 > K.WALL + 52 * K.CARD_T              # ... and its under face clears the deck


def test_open_flap_lies_flat_in_front_of_the_mouth():
    tip = K.tongue_tip({})
    assert tip[0] == pytest.approx(-(K.FLAP_L + K.TONGUE_L)) and tip[2] == pytest.approx(K.HINGE_Z)
    assert K.in_box([tip])[0] > 0.03


def test_dust_flaps_turn_in_across_the_mouth():
    l = K.box_fk({"dust_l": 90.0})["dust_l"]
    r = K.box_fk({"dust_r": -90.0})["dust_r"]
    assert (l[1] + l[0] @ np.array([-K.DUST_L, 0, 0]))[1] < l[1][1] - 0.019
    assert (r[1] + r[0] @ np.array([-K.DUST_L, 0, 0]))[1] > r[1][1] + 0.019
    assert K.DUST_H < 52 * K.CARD_T                                    # the tongue passes over them


def test_box_parts_do_not_overlap_when_open():
    bodies = K.box_fk({})
    boxes = []
    for name, boards in K.BOX_BOARDS.items():
        R, p = bodies[name]
        for c, s in boards:
            c = p + R @ np.array(c)
            boxes.append((name, c - np.array(s) / 2, c + np.array(s) / 2))
    for i, (na, lo_a, hi_a) in enumerate(boxes):
        for nb, lo_b, hi_b in boxes[i + 1:]:
            if na == nb:
                continue
            assert (np.minimum(hi_a, hi_b) - np.maximum(lo_a, lo_b)).min() <= 1e-9, (na, nb)


def test_in_box_measures_from_the_inside_space():
    assert K.in_box([[0.045, 0.0, 0.010]])[0] == 0.0
    assert K.in_box([[-0.002, 0.0, 0.010]])[0] == pytest.approx(0.002)
    assert K.in_box([[0.045, K.IN_W / 2 + 0.001, 0.010]])[0] == pytest.approx(0.001)
    assert K.in_box([[0.045, 0.0, K.WALL - 0.001]])[0] == pytest.approx(0.001)


# -- sorting the cards ----------------------------------------------------------------------------------------------------
def test_all_cards_in_the_box():
    s = T.sort_cards(boxed(), BOX_R, BOX_P)
    assert s["inside"] == 52 and s["width"] == 0.0


def test_cards_flush_with_the_mouth_still_count_as_in():
    assert T.sort_cards(boxed(back=K.IN_L - K.CARD_L), BOX_R, BOX_P)["inside"] == 52


def test_cards_sticking_two_millimetres_out_do_not_count():
    assert T.sort_cards(boxed(back=K.IN_L - K.CARD_L + 0.002), BOX_R, BOX_P)["inside"] == 0


def test_two_cards_left_on_the_strip():
    cards = boxed(50) | {n: v for n, v in list(pile().items())[50:]}
    s = T.sort_cards(cards, BOX_R, BOX_P)
    assert s["inside"] == 50 and s["flat"] == 2


def test_squared_pile_measures_about_a_card():
    s = T.sort_cards(pile(), BOX_R, BOX_P)
    assert s["width"] == pytest.approx(K.CARD_W, abs=1e-4) and s["length"] == pytest.approx(K.CARD_L, abs=1e-4)


def test_pile_width_does_not_depend_on_which_way_the_pile_lies():
    cards = {}
    for k, (n, (pos, _)) in enumerate(pile().items()):
        cards[n] = (pos, K.yaw_quat(math.radians(30.0)))
    s = T.sort_cards(cards, BOX_R, BOX_P)
    assert s["width"] == pytest.approx(K.CARD_W, abs=1e-4)


def test_a_card_on_edge_is_not_flat():
    cards = pile()
    n = T.CARDS[10]
    cards[n] = (cards[n][0], K._quat(K._rz(-math.pi / 2) @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.0]])))
    assert T.sort_cards(cards, BOX_R, BOX_P)["flat"] == 51


def test_box_moved_and_turned_is_followed():
    yaw = math.radians(20.0)
    R = K._rz(yaw)
    p = BOX_P + np.array([0.02, 0.03, 0.0])
    cards = {n: (p + R @ (pos - BOX_P), K._quat(R @ K._rotation(q))) for n, (pos, q) in boxed().items()}
    assert T.sort_cards(cards, R, p)["inside"] == 52
    assert T.sort_cards(cards, BOX_R, BOX_P)["inside"] == 0


# -- the flap -------------------------------------------------------------------------------------------------------------
def test_tucked():
    s = T.box_shut({"flap": 88.0, "tongue": 92.0, "dust_l": 80.0, "dust_r": -80.0})
    assert s["shut"] and s["tucked"] and s["dust"]


def test_flap_shut_but_tongue_outside_is_not_tucked():
    s = T.box_shut({"flap": 88.0, "tongue": 70.0, "dust_l": 80.0, "dust_r": -80.0})     # the tongue lies over the front panel
    assert s["shut"] and not s["tucked"]


def test_flap_half_shut_is_not_tucked():
    assert not T.box_shut({"flap": 60.0, "tongue": 115.0, "dust_l": 80.0, "dust_r": -80.0})["tucked"]


def test_tongue_folded_flat_against_the_flap_is_not_tucked():
    assert not T.box_shut({"flap": 90.0, "tongue": 175.0, "dust_l": 80.0, "dust_r": -80.0})["tucked"]


def test_dust_flap_left_out():
    assert not T.box_shut({"flap": 88.0, "tongue": 92.0, "dust_l": 80.0, "dust_r": 30.0})["dust"]
    assert not T.box_shut({"flap": 88.0, "tongue": 92.0, "dust_l": -30.0, "dust_r": -80.0})["dust"]


# -- the rule -------------------------------------------------------------------------------------------------------------
FULL = dict(inside=52, tucked=True, dust=True, box_tilt=0.0, rest=True, clear=True)


def rule(**kw):
    return T.score_from(**(FULL | kw))


def test_full_score():
    assert rule() == 1.0


@pytest.mark.parametrize("fault", [dict(tucked=False), dict(dust=False), dict(box_tilt=20.0), dict(rest=False), dict(clear=False)])
def test_all_cards_in_but_one_condition_short(fault):
    assert rule(**fault) == 0.75


def test_fifty_cards_in():
    assert rule(inside=50, tucked=False, dust=False) == 0.5
    assert rule(inside=51) == 0.5                                     # a shut flap does not make up for a card left out


def test_half_the_cards_in():
    assert rule(inside=26, tucked=False, dust=False) == 0.25
    assert rule(inside=49, tucked=False, dust=False) == 0.25


def test_fewer_than_half_in():
    assert rule(inside=25, tucked=False, dust=False) == 0.0
    assert rule(inside=0, tucked=True, dust=True) == 0.0              # an empty box tucked shut earns nothing


def test_nothing_done():
    cards = {n: T.card_start(k) for k, n in enumerate(T.CARDS)}
    s = T.sort_cards(cards, BOX_R, BOX_P)
    shut = T.box_shut({n: c["start"] for n, c in K.CREASES.items()})
    assert T.score_from(s["inside"], shut["tucked"], shut["dust"], 0.0, True, True) == 0.0


def test_thresholds():
    assert T.HALF == 26 and T.ALMOST == 50 and T.HOLD == 40 and T.CLEAR == pytest.approx(0.03)
    assert T.IN_TOL == pytest.approx(0.001) and T.SHUT == 80.0 and T.DUST == 60.0


# -- the written rule -------------------------------------------------------------------------------------------------------
def test_task_json_matches_the_code():
    path = HERE / "task.json"
    if not path.exists():
        pytest.skip("task.json not written yet")
    j = json.loads(path.read_text())
    assert j["instruction"] == T.INSTRUCTION
    assert len(j["title"]) <= 120 and len(j["context"]) <= 1000 and len(j["fidelity"]) <= 500 and len(j["scores"]) <= 300
    for word in ("52", "50", "26", "3 cm", "2 s"):
        assert word in j["scoring"], word


def test_readme_gives_the_same_instruction():
    path = HERE / "README.md"
    if not path.exists():
        pytest.skip("README not written yet")
    assert T.INSTRUCTION in path.read_text()
