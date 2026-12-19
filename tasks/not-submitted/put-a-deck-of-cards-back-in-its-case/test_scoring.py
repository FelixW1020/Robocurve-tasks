"""Offline checks of the scoring rule and the case's geometry (no simulator needed).

    python -m pytest -q test_scoring.py
"""
import json
import math
import pathlib

import numpy as np
import pytest

import casekit as K
import task as T

HERE = pathlib.Path(__file__).resolve().parent
BOX_R, BOX_P = np.eye(3), np.array([T.BOX_XY[0], T.BOX_XY[1], T.TABLE])


def start():
    return {n: T.card_start(k) for k, n in enumerate(T.CARDS)}


def boxed(n=T.COUNT, back=0.0, lift=0.0):
    """n cards squared in the case's base, ``back`` short of its far end, ``lift`` above its floor."""
    x = T.BOX_XY[0] + K.CASE_L - K.CASE_T - K.CARD_L / 2 - back
    return {T.CARDS[k]: (np.array([x, T.BOX_XY[1], T.TABLE + K.CASE_T + lift + (k + 0.5) * K.CARD_T]), K.yaw_quat(-math.pi / 2))
            for k in range(n)}


# -- the layout ----------------------------------------------------------------------------------------------------------
def test_deck_is_52_real_cards():
    assert T.COUNT == 52 and len(T.CARDS) == 52
    assert K.CARD_W == pytest.approx(0.0635) and K.CARD_L == pytest.approx(0.0889)
    assert 52 * K.CARD_T == pytest.approx(0.01508, abs=2e-4)          # a measured deck: 15.15 mm


def test_deck_starts_squared_on_the_strip_every_card_its_own_body():
    s = T.sort_cards(start(), BOX_R, BOX_P)
    assert s["inside"] == 0 and s["flat"] == 52
    assert s["width"] < K.CARD_W + 0.001 and s["length"] < K.CARD_L + 0.001      # offsets under half a millimetre
    assert len({tuple(np.round(T.card_start(k)[0], 6)) for k in range(52)}) == 52
    lo = min(T.card_start(k)[0][0] for k in range(52)) - K.CARD_L / 2
    hi = max(T.card_start(k)[0][0] for k in range(52)) + K.CARD_L / 2
    assert T.STRIP_X[0] < lo and hi < T.STRIP_X[1]


def test_start_offsets_are_fixed_numbers():
    a, b = T._offsets(), T._offsets()
    assert np.array_equal(a, b) and len(a) == 52
    assert np.abs(a[:, 0]).max() <= T.SPREAD[0] and np.abs(a[:, 1]).max() <= T.SPREAD[1]


def test_strip_is_a_1x2_and_stands_higher_than_the_base():
    assert (T.STRIP_T, T.STRIP_W) == pytest.approx((0.019, 0.038))
    assert T.STRIP_T > K.BASE_H + 0.003                               # the deck passes over the base's end wall
    assert T.BOX_XY[0] - T.STRIP_X[1] < 0.001                         # the case lies against the strip's end
    assert T.STRIP_W < K.CARD_W                                       # the deck overhangs the strip on both sides


# -- the case -----------------------------------------------------------------------------------------------------------
def test_case_sizes_follow_from_the_makers():
    assert (K.CASE_L, K.CASE_W, K.CASE_H) == pytest.approx((3.625 * 0.0254, 2.625 * 0.0254, 1.125 * 0.0254))
    assert K.IN_W - K.CARD_W == pytest.approx(0.0016, abs=2e-4) and K.IN_L - K.CARD_L == pytest.approx(0.0016, abs=2e-4)
    assert K.IN_H > 52 * K.CARD_T + 0.005


def test_deck_stands_proud_of_the_base_and_under_the_shut_lid():
    top = K.CASE_T + 52 * K.CARD_T
    assert K.BASE_H < top < K.CASE_H - K.CASE_T


def test_lid_shut_sits_on_the_base():
    R, p = K.case_fk(0.0)["lid"]
    pts = np.array([p + R @ (np.array(c) + np.array(s) * np.array(sg) / 2) for c, s in K.CASE_BOARDS["lid"]
                    for sg in ((1, 1, 1), (-1, -1, -1))])
    assert pts[:, 2].min() == pytest.approx(K.BASE_H, abs=1e-9) and pts[:, 2].max() == pytest.approx(K.CASE_H, abs=1e-9)
    assert pts[:, 1].min() == pytest.approx(-K.CASE_W / 2, abs=1e-9) and pts[:, 1].max() == pytest.approx(K.CASE_W / 2, abs=1e-9)


def test_lid_starts_standing_open_past_upright_on_the_right():
    assert 95.0 <= K.LID_START <= 125.0
    edge = K.lid_edge(K.LID_START)
    assert edge[1] < -K.CASE_W / 2 and edge[2] > K.BASE_H + 0.05
    assert K.lid_edge(0.0)[1] == pytest.approx(K.CASE_W / 2) and K.lid_edge(0.0)[2] == pytest.approx(K.BASE_H)


def test_open_lid_is_clear_of_the_base_and_of_the_decks_path():
    R, p = K.case_fk(K.LID_START)["lid"]
    for c, s in K.CASE_BOARDS["lid"]:
        corners = np.array([p + R @ (np.array(c) + np.array(s) * np.array([i, j, k]) / 2)
                            for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)])
        assert corners[:, 1].max() <= -K.CASE_W / 2 + 1e-9             # nothing of it over the base


def test_catch_numbers():
    assert 0.0 < K.CAUGHT < K.AJAR < K.AJAR_ZONE
    press = K.CATCH_K * math.radians(K.AJAR - K.CAUGHT) / K.CASE_W      # N on the lid's free edge to pass the catch
    assert 0.1 < press < 1.0
    weight = K.PART_MASS["lid"] * 9.81 * (K.CASE_W / 2) / K.CASE_W      # the lid's own weight, as a force at its free edge
    assert weight < press                                               # the lid does not catch by falling shut


def test_in_box_measures_from_the_inside_space():
    assert K.in_box([[0.045, 0.0, 0.010]])[0] == 0.0
    assert K.in_box([[-0.001, 0.0, 0.010]])[0] == pytest.approx(0.001 + K.CASE_T)
    assert K.in_box([[0.045, K.IN_W / 2 + 0.001, 0.010]])[0] == pytest.approx(0.001)


# -- sorting the cards ----------------------------------------------------------------------------------------------------
def test_all_cards_in_the_case():
    assert T.sort_cards(boxed(), BOX_R, BOX_P)["inside"] == 52


def test_cards_hung_on_the_end_wall_do_not_count():
    cards = boxed()
    for k in range(40, 52):                                           # twelve cards with their rear ends on the base's end wall
        pos, q = cards[T.CARDS[k]]
        cards[T.CARDS[k]] = (pos - np.array([0.003, 0.0, 0.0]), q)
    assert T.sort_cards(cards, BOX_R, BOX_P)["inside"] == 40


def test_cards_left_on_the_strip_do_not_count():
    cards = boxed(50) | {n: v for n, v in list(start().items())[50:]}
    s = T.sort_cards(cards, BOX_R, BOX_P)
    assert s["inside"] == 50 and s["flat"] == 2


def test_case_moved_and_turned_is_followed():
    yaw = math.radians(20.0)
    R = K._rz(yaw)
    p = BOX_P + np.array([0.02, 0.03, 0.0])
    cards = {n: (p + R @ (pos - BOX_P), K._quat(R @ K._rotation(q))) for n, (pos, q) in boxed().items()}
    assert T.sort_cards(cards, R, p)["inside"] == 52
    assert T.sort_cards(cards, BOX_R, BOX_P)["inside"] == 0


# -- the rule -------------------------------------------------------------------------------------------------------------
FULL = dict(inside=52, shut=True, caught=True, box_tilt=0.0, rest=True, clear=True)


def rule(**kw):
    return T.score_from(**(FULL | kw))


def test_full_score():
    assert rule() == 1.0


@pytest.mark.parametrize("fault", [dict(shut=False), dict(caught=False), dict(box_tilt=20.0), dict(rest=False), dict(clear=False)])
def test_all_cards_in_but_one_condition_short(fault):
    assert rule(**fault) == 0.75


def test_fifty_cards_in():
    assert rule(inside=50, shut=False, caught=False) == 0.5
    assert rule(inside=51) == 0.5                                     # a caught lid does not make up for a card left out


def test_half_the_cards_in():
    assert rule(inside=26, shut=False, caught=False) == 0.25
    assert rule(inside=49, shut=False, caught=False) == 0.25


def test_fewer_than_half_in():
    assert rule(inside=25, shut=False, caught=False) == 0.0
    assert rule(inside=0) == 0.0                                      # an empty case shut and caught earns nothing


def test_nothing_done():
    s = T.sort_cards(start(), BOX_R, BOX_P)
    assert T.score_from(s["inside"], False, False, 0.0, True, True) == 0.0


def test_thresholds():
    assert T.HALF == 26 and T.ALMOST == 50 and T.HOLD == 40 and T.CLEAR == pytest.approx(0.03)
    assert T.IN_TOL == pytest.approx(0.001) and T.SHUT == 2.0 and T.BOX_FLAT == 10.0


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
