"""Offline checks of the cannula task's geometry and scoring rule (no simulator needed).

    python -m pytest -q test_scoring.py
"""
from __future__ import annotations

import json
import math
import os
import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CANN_RIG", "full")

import cannkit as K  # noqa: E402
import task as T  # noqa: E402


# -- geometry ----------------------------------------------------------------------------------------------------------
def test_head_pieces_are_solid_hulls():
    pieces = K.head_pieces()
    assert len(pieces) >= 15
    for pts, _ in pieces:
        assert len(K.hull_faces(pts)) >= 4


def test_nostrils_open_downward_inside_the_nose():
    for side in (1.0, -1.0):
        lo, hi = K.nostril_box(side)
        assert K.NOSE_TIP < lo[0] < hi[0] <= K.NOSE_BACK + 0.003
        assert abs(lo[1]) <= K.NOSE_HW and abs(hi[1]) <= K.NOSE_HW
        assert hi[2] - lo[2] == pytest.approx(0.010)
        assert (hi[1] - lo[1]) > 2 * K.PRONG_R and (hi[0] - lo[0]) > 2 * K.PRONG_R


def test_prongs_are_spaced_like_the_nostrils():
    mid = (K.NOSTRIL_Y[0] + K.NOSTRIL_Y[1]) / 2
    assert K.PRONG_GAP / 2 == pytest.approx(mid, abs=0.0005)


def test_ear_groove_is_wider_than_the_tube():
    (x0, x1), (y0, y1), (z0, z1) = K.EAR_ROOT
    assert y1 - K.head_half_width(z1) > 2 * K.R_TUBE + 0.002           # room on top of the root beside the head
    assert K.PINNA_Z[1] - z1 >= 0.010                                    # the pinna stands above it
    assert K.PINNA_Y1 - K.head_half_width(z1 - 0.02) > 0.012             # the hollow behind the ear


def test_loop_layout_closes_and_links_are_joined():
    lay = K.lariat_layout(T.DROP)
    lay.pop("slider")
    assert len(lay) == 2 * K.N_SIDE + 2 + K.N_SUP <= 64
    half = np.array([K.SEG / 2, 0.0, 0.0])
    for tag in "LR":
        for i in range(1, K.N_SIDE):
            a, b = lay[f"{tag}{i - 1}"], lay[f"{tag}{i}"]
            assert np.linalg.norm(a[0] + a[1] @ half - (b[0] - b[1] @ half)) < 1e-9
            assert np.linalg.det(b[1]) == pytest.approx(1.0)
    end_l = lay[f"L{K.N_SIDE - 1}"][0] + lay[f"L{K.N_SIDE - 1}"][1] @ half
    end_r = lay[f"R{K.N_SIDE - 1}"][0] + lay[f"R{K.N_SIDE - 1}"][1] @ half
    assert end_l[0] == pytest.approx(K.TUBE_OFF, abs=1e-6) and end_r[0] == pytest.approx(-K.TUBE_OFF, abs=1e-6)
    assert end_l[1] == pytest.approx(end_r[1], abs=1e-9)
    assert lay["wye"][0][1] == pytest.approx(end_l[1] + K.WYE[1] / 2)


def test_loop_is_straight_where_the_hands_take_it():
    lay = K.lariat_layout(T.DROP)
    reach = K.BAR[0] / 2 + K.STRAIGHT * K.SEG
    assert reach > T.PINCH_Y + 0.008 and T.PINCH_Y > T.BOARD[1] / 2 + 0.010
    for i in range(K.STRAIGHT):
        assert abs(lay[f"L{i}"][0][1]) < 1e-9 and abs(lay[f"R{i}"][0][1]) < 1e-9


def test_slider_slot_takes_both_tubes():
    assert K.SLOT[0] >= 2 * (K.TUBE_OFF + K.R_TUBE) and K.SLOT[1] > 2 * K.R_TUBE
    assert K.SLIDER[0] > K.SLOT[0] and K.SLIDER[1] > K.SLOT[1]
    assert len(K.slider_boxes()) == 4


def test_objects_and_instruction():
    names = [o.name for o in T.OBJECTS]
    assert names == [T.HEAD, T.BOARD_N, T.CANNULA, T.SLIDER]
    assert "manikin" in T.INSTRUCTION and "patient" not in T.INSTRUCTION


# -- the fit of the prongs ---------------------------------------------------------------------------------------------
def _seated(up_deg=20.0, lift=0.007, dy=0.0, yaw=0.0):
    hp = T.head_pos()
    d = np.array([math.sin(math.radians(up_deg)), 0.0, math.cos(math.radians(up_deg))])
    tip = np.array([hp[0] + (K.NOSTRIL_X[0] + K.NOSTRIL_X[1]) / 2, hp[1] + dy, hp[2] + K.NOSE_Z0 + lift])
    pos = tip - (K.BAR[1] / 2 + K.PRONG_L) * d
    x = np.array([math.sin(yaw), math.cos(yaw), 0.0])
    rot = np.column_stack([x, -d, np.cross(x, -d)])
    return pos, K.quat_of(rot), hp


def test_prongs_in_both_nostrils():
    pos, quat, hp = _seated()
    fit = K.prong_fit(pos, quat, hp)
    assert fit["in"] == [True, True] and min(fit["depth"]) == pytest.approx(0.007, abs=1e-6)
    assert fit["up_deg"] == pytest.approx(20.0, abs=1e-6) and fit["back"] > 0


def test_prongs_below_the_nose_are_not_in():
    pos, quat, hp = _seated(lift=-0.003)
    assert K.prong_fit(pos, quat, hp)["in"] == [False, False]


def test_prongs_shifted_sideways_miss_a_nostril():
    pos, quat, hp = _seated(dy=0.006)
    assert K.prong_fit(pos, quat, hp)["in"] != [True, True]


def test_prongs_pointing_out_fail_the_direction_test():
    pos, quat, hp = _seated(up_deg=-30.0)
    fit = K.prong_fit(pos, quat, hp)
    assert fit["back"] < 0


# -- a tube over an ear ------------------------------------------------------------------------------------------------
def _tube(side=1.0, over=True, behind=True, out=0.0):
    hp = T.head_pos()
    top = K.EAR_ROOT[2][1]
    pts = [[-0.09 + 0.012 * i, side * (0.02 + 0.006 * i), 0.15 + 0.005 * i] for i in range(8)]          # across the cheek
    if over:
        pts += [[-0.015 + 0.008 * i, side * (0.072 + out), top + 0.003] for i in range(3)]                  # on top of the ear's root
    if behind:
        pts += [[0.012, side * (0.075 + out), top - 0.015 - 0.012 * i] for i in range(4)]                   # down behind it
    return np.array(pts) + hp, hp


def test_tube_over_and_behind_an_ear_counts():
    for side in (1.0, -1.0):
        pts, hp = _tube(side)
        assert K.ear_fit(pts, hp, side)["on"]


def test_tube_only_laid_on_top_does_not_count():
    pts, hp = _tube(behind=False)
    assert not K.ear_fit(pts, hp, 1.0)["on"]


def test_tube_hanging_behind_without_going_over_does_not_count():
    pts, hp = _tube(over=False)
    assert not K.ear_fit(pts, hp, 1.0)["on"]


def test_tube_outside_the_pinna_does_not_count():
    pts, hp = _tube(out=0.03)
    assert not K.ear_fit(pts, hp, 1.0)["on"]


def test_tube_on_the_wrong_ear_does_not_count():
    pts, hp = _tube(1.0)
    assert not K.ear_fit(pts, hp, -1.0)["on"]


# -- the score ----------------------------------------------------------------------------------------------------------
def test_score_tiers():
    f = T.score_from
    assert f(False, 2, True, True, True, False) == 0.0
    assert f(True, 0, False, True, True, False) == 0.25
    assert f(True, 1, False, True, True, False) == 0.5
    assert f(True, 2, False, True, True, False) == 0.75
    assert f(True, 2, True, False, True, False) == 0.75
    assert f(True, 2, True, True, False, False) == 0.75
    assert f(True, 2, True, True, True, False) == 1.0
    assert f(True, 2, True, True, True, True) == 0.0
    assert f(True, 1, True, True, True, False) == 0.5


def _state(slider_gap=0.022, clear=True):
    pos, quat, hp = _seated()
    left, _ = _tube(1.0)
    right, _ = _tube(-1.0)
    lar = K.LariatState(pos=pos, quat_xyzw=np.array(quat), lin_vel=np.zeros(3), ang_vel=np.zeros(3), low=hp, high=hp + 0.3,
                        left=left, right=right, wye=hp + [-0.07, 0, 0.02], supply=np.zeros((K.N_SUP, 3)) + hp, speed=0.0)
    sl = hp + [-0.07, 0.0, K.CHIN_Z - slider_gap]
    ring = K.KitState(pos=sl, quat_xyzw=np.array([0, 0, 0, 1.0]), lin_vel=np.zeros(3), ang_vel=np.zeros(3), low=sl - 0.01, high=sl + 0.01)
    T._SEEN["hands"] = {"left": {"tool": hp + ([0.2, 0.3, 0.2] if clear else [-0.07, 0.01, K.CHIN_Z - slider_gap])}, "right": {"tool": hp + [0.2, -0.3, 0.2]}}
    T._SEEN["void"] = ""
    return {T.CANNULA: lar, T.SLIDER: ring}


def test_full_score_state():
    assert T.score(_state()) == 1.0 and T.success(_state())


def test_slider_left_down_scores_three_quarters():
    assert T.score(_state(slider_gap=0.09)) == 0.75


def test_gripper_still_on_the_slider_scores_three_quarters():
    assert T.score(_state(clear=False)) == 0.75


def test_slider_tight_under_the_chin_is_void():
    assert T.score(_state(slider_gap=0.004)) == 0.0


def test_task_json_matches_the_task_file():
    p = HERE / "task.json"
    if not p.exists():
        pytest.skip("task.json not written yet")
    j = json.loads(p.read_text())
    for key in ("title", "category", "instruction", "setup", "scoring", "run_limit", "fidelity", "scores"):
        assert j.get(key), key
    assert j["instruction"] == T.INSTRUCTION
    assert len(j["title"]) <= 120 and len(j["fidelity"]) <= 500 and len(j.get("context", "")) <= 1000 and len(j["scores"]) <= 300
    assert j["category"] in ("Other", "Societal relatability")
