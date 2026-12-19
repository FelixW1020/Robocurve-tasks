"""Scoring, geometry and dial-reading rules of the thermometer task, checked without the simulator.

    python -m pytest test_scoring.py -q        (needs yam_arena on the path, as on the evaluation instance)
"""
import math
import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import demo as D  # noqa: E402
import task as T  # noqa: E402
import thermokit as K  # noqa: E402

UPRIGHT = (0.0, 0.0, 0.0, 1.0)


# -- the scoring ladder ------------------------------------------------------------------------------------------------
def test_untouched_scores_zero():
    assert T.score_from(6.0, 6.0, True, True) == 0.0
    assert T.score_from(-5.0, -5.0, True, True) == 0.0


def test_turned_the_wrong_way_scores_zero():
    assert T.score_from(9.0, 6.0, True, True) == 0.0
    assert T.score_from(-11.0, -5.0, True, True) == 0.0


def test_partial_credit_by_remaining_error():
    assert T.score_from(4.5, 6.0, True, True) == 0.25                # a degree and a half closer
    assert T.score_from(5.5, 6.0, True, True) == 0.0                 # less than a degree closer does not count
    assert T.score_from(3.0, 6.0, True, True) == 0.5
    assert T.score_from(-3.4, 6.0, True, True) == 0.5                # overshot, but within 3.5 F


def test_within_two_degrees():
    assert T.score_from(1.9, 6.0, True, True) == 1.0
    assert T.score_from(-2.0, -5.0, True, True) == 1.0
    assert T.score_from(1.0, 6.0, True, False) == 0.75               # still held
    assert T.score_from(1.0, 6.0, False, True) == 0.75               # taken out of the ice
    assert T.score_from(2.1, 6.0, True, True) == 0.5


def test_off_the_table_scores_zero():
    assert T.score_from(0.0, 6.0, False, True, fell=True) == 0.0


# -- the dial's arithmetic ---------------------------------------------------------------------------------------------
def test_reading_follows_the_head():
    assert T.shown(32.0, 0.0, 6.0) == pytest.approx(38.0)
    assert T.shown(32.0, T.needed_turn(6.0), 6.0) == pytest.approx(32.0)
    assert T.shown(32.0, T.needed_turn(-5.0), -5.0) == pytest.approx(32.0)
    assert T.needed_turn(6.0) < 0 < T.needed_turn(-5.0)              # reading high: turn the head clockwise
    assert math.degrees(abs(T.needed_turn(6.0))) == pytest.approx(6.0 * 300.0 / 220.0)


def test_pointer_swings_clockwise_as_it_warms():
    assert T.pointer_angle(32.0) == 0.0
    assert T.pointer_angle(70.0) < 0.0


def test_scale_and_marks():
    assert K.scale_angle(32.0) == 0.0                                # a true dial has 32 F under the pointer
    assert K.scale_angle(38.0, 6.0) == 0.0                           # one 6 F out has 38 F there
    assert K.scale_angle(220.0) - K.scale_angle(0.0) == pytest.approx(300.0)
    art = K.dial_art(0.0)
    ticks = [b for b in art if b[3] in (pytest.approx(K.MINOR_R[1] - K.MINOR_R[0]), pytest.approx(K.MAJOR_R[1] - K.MAJOR_R[0]))]
    assert len(ticks) >= 111
    assert all(math.hypot(b[0], b[1]) < K.FACE_R for b in art)       # everything printed is on the face


# -- where the thermometer is --------------------------------------------------------------------------------------------
def test_standing_in_the_ice_at_the_start():
    assert T.in_ice(T.tip_start(), UPRIGHT)
    pts = T.stem_points(T.tip_start(), UPRIGHT)
    assert pts["top"][2] - T.TOP == pytest.approx(T.TIP_REST + K.STEM_L + K.NUT_H + K.HEAD_H, abs=0.001)
    assert pts["nut"][2] - T.TOP > T.GLASS_H                          # the handle clears the rim
    assert np.allclose(pts["end"][:2] - pts["tip"][:2], (K.HANDLE[1] - K.HANDLE_BACK) * T.HANDLE_DIR[:2])


def test_lifted_out_or_laid_down_is_not_in_the_ice():
    assert not T.in_ice(T.tip_start() + [0.0, 0.0, 0.08], UPRIGHT)   # dimple above the ice
    assert not T.in_ice(T.tip_start() + [0.10, 0.0, 0.0], UPRIGHT)   # beside the glass
    lean = (math.sin(math.radians(15)), 0.0, 0.0, math.cos(math.radians(15)))     # 30 degrees over
    assert not T.in_ice(T.tip_start(), lean)


def test_scene_loads():
    names = [o.name for o in T.OBJECTS]
    assert names == [T.GLASS, T.THERMO]
    for o in T.OBJECTS:
        o._check()
    thermo = T.OBJECTS[1]
    assert thermo.offset == T.OFFSET and abs(T.OFFSET) > T.TOL


# -- reading the dial in a camera picture ----------------------------------------------------------------------------------
BACKDROP, RIM, FACE, INK, HAND = (190, 160, 120), (150, 152, 156), (247, 247, 242), (22, 22, 24), (217, 22, 16)


def picture(offset: float, sense: float = 32.0, turned_deg: float = 0.0, shift=(0.0, 0.0), size=(320, 176), sub: int = 3,
            noise: float = 0.0, seed: int = 0) -> np.ndarray:
    """What the right wrist camera sees of a dial that reads ``offset`` high, its head held in the fingertips with its
    centre ``shift`` (m, tool x and y) off the tool point and turned ``turned_deg`` since it was taken: every pixel
    is the mean of ``sub`` x ``sub`` rays cast onto the dial face through the rig's calibrated camera."""
    width, height = size
    pos, right, up, fwd, lens = D.wrist_camera("right", width, height)
    us = (np.arange(width * sub) + 0.5) / sub - 0.5
    vs = (np.arange(height * sub) + 0.5) / sub - 0.5
    uu, vv = np.meshgrid(us, vs)
    ray = fwd + ((uu - lens.cx) / lens.fx)[..., None] * right - ((vv - lens.cy) / lens.fy)[..., None] * up
    t = -pos[2] / ray[..., 2]
    x, y = pos[0] + t * ray[..., 0] - shift[0], pos[1] + t * ray[..., 1] - shift[1]
    r = np.hypot(x, y)
    img = np.empty(x.shape + (3,))
    img[:] = BACKDROP
    img[r <= K.HEAD_R] = RIM
    img[r <= K.FACE_R] = FACE
    # the dial's own frame: its +y is the tool's -y (toward the camera) and its +x the tool's +x
    xh, yh = x, -y
    on_face = r <= K.FACE_R
    for cx, cy, sx, sy, turn in K.dial_art(offset):
        c, s = math.cos(-turn), math.sin(-turn)
        lx, ly = c * (xh - cx) - s * (yh - cy), s * (xh - cx) + c * (yh - cy)
        img[on_face & (np.abs(lx) <= sx / 2) & (np.abs(ly) <= sy / 2)] = INK
    at = math.radians((sense - 32.0) * K.DEG_PER_F + turned_deg)      # the pointer: clockwise from the dial's +y
    along, across = xh * math.sin(at) + yh * math.cos(at), xh * math.cos(at) - yh * math.sin(at)
    img[on_face & (np.abs(across) <= K.POINTER_W / 2) & (along >= -0.005) & (along <= K.POINTER_L)] = HAND
    img = img.reshape(height, sub, width, sub, 3).mean(axis=(1, 3))
    if noise:
        img = img + np.random.default_rng(seed).normal(0.0, noise, img.shape)
    return np.clip(img, 0, 255).astype(np.uint8)


def test_dial_is_in_the_picture_where_the_reader_looks():
    cam = D.wrist_camera("right", 320, 176)
    u, v = D.dial_pixels(cam, np.array([0.0177]), np.array([-80.0, 0.0, 55.0]))
    assert np.all((u > 0) & (u < 319) & (v > 0) & (v < 175))


@pytest.mark.parametrize("offset", [6.0, -5.0, 0.0, 9.0])
@pytest.mark.parametrize("shift", [(0.0, 0.0), (0.0004, -0.0006), (-0.0003, 0.0007)])
def test_reads_the_dial_before_any_turn(offset, shift):
    got = D.read_dial(picture(offset, shift=shift, noise=2.0))
    assert got["ok"], got
    assert got["reads_f"] == pytest.approx(32.0 + offset, abs=0.7)


@pytest.mark.parametrize("offset, turned", [(6.0, -8.18), (6.0, -4.0), (-5.0, 6.82), (-5.0, 12.0)])
def test_reads_the_dial_after_a_turn(offset, turned):
    got = D.read_dial(picture(offset, turned_deg=turned, noise=2.0))
    assert got["ok"], got
    assert got["reads_f"] == pytest.approx(32.0 + offset + turned / K.DEG_PER_F, abs=0.7)


def test_reads_a_warming_stem():
    got = D.read_dial(picture(6.0, sense=40.0))
    assert got["ok"] and got["reads_f"] == pytest.approx(46.0, abs=0.7)


def test_one_correction_from_the_reading_lands_within_tolerance():
    for offset in (6.0, -5.0):
        got = D.read_dial(picture(offset, shift=(0.0003, 0.0005), noise=2.0))
        turn = math.degrees(T.needed_turn(got["reads_f"] - 32.0))
        assert abs(T.cal_error(math.radians(turn), offset)) <= 1.0


def test_no_dial_no_reading():
    blank = np.full((176, 320, 3), 200, np.uint8)
    assert not D.read_dial(blank)["ok"]
