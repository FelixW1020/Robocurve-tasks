"""Offline checks of the helmet task's scoring rule and geometry (no simulator needed).

    python -m pytest -q test_scoring.py
"""
import importlib
import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from yam_arena import task_file  # noqa: E402


def load(lot="A", rig="full"):
    os.environ["HELM_LOT"], os.environ["HELM_RIG"] = lot, rig
    return task_file.load(os.path.join(HERE, "task.py")).module


T = load()
K = T.K
Q0 = (0.0, 0.0, 0.0, 1.0)


def rz(deg):
    h = math.radians(deg) / 2
    return (0.0, 0.0, math.sin(h), math.cos(h))


def ry(deg):
    h = math.radians(deg) / 2
    return (0.0, math.sin(h), 0.0, math.cos(h))


# -- the scoring rule ------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("args, want", [
    ((False, False, False, False, True, True, None), 0.0),          # helmet not on the head
    ((True, False, False, False, True, True, None), 0.25),          # on the head, not level
    ((True, False, True, False, True, True, None), 0.25),           # buckled, but the helmet is not level: no more
    ((True, True, False, False, True, True, None), 0.5),            # level and forward, buckle open
    ((True, True, True, True, True, True, None), 0.75),             # fastened with a twisted strap
    ((True, True, True, False, False, True, None), 0.75),           # fastened, a gripper still on it
    ((True, True, True, False, True, False, None), 0.75),           # fastened, still moving
    ((True, True, True, False, True, True, None), 1.0),
    ((True, True, True, False, True, True, "the helmet fell off the table at step 9"), 0.0),
])
def test_score_from(args, want):
    assert T.score_from(*args) == want


def test_nothing_done_scores_zero():
    T._clear()
    assert T.score(None) == 0.0 and not T.success(None)


def test_report_has_every_number():
    T._clear()
    r = T.report(None)
    for key in ("score", "on_head", "level", "rim_mm", "tilt_deg", "yaw_deg", "latched", "under_chin", "twist_deg", "released", "still"):
        assert key in r


# -- the helmet on the head -----------------------------------------------------------------------------------------------
def test_seated_helmet_is_level_and_forward():
    hp = T.head_pos()
    pos, quat = K.seated_pose(hp)
    f = K.helmet_fit(pos, quat, hp)
    assert T.RIM[0] <= f["rim"] <= T.RIM[1] and f["tilt"] < 0.1 and abs(f["yaw"]) < 0.1 and f["off"] < 1e-6
    assert abs(f["rim"] - 0.018) < 1e-6          # about one finger above the brow line


def test_tilted_back_helmet_is_not_level():
    hp = T.head_pos()
    pos, _ = K.seated_pose(hp)
    f = K.helmet_fit(pos, ry(20.0), hp)           # front up
    assert f["tilt"] > T.TILT and f["rim"] > T.RIM[1]


def test_backwards_helmet_is_not_forward():
    hp = T.head_pos()
    pos, _ = K.seated_pose(hp)
    f = K.helmet_fit(pos, rz(180.0), hp)
    assert abs(f["yaw"]) > T.BACKWARDS


def test_helmet_on_its_stand_is_not_on_the_head():
    pos, quat = T.helmet_start()
    f = K.helmet_fit(pos, quat, T.head_pos())
    assert f["off"] > T.ON_HEAD[0]


def test_helmet_fits_over_the_head_with_a_few_mm():
    """Seated, the fit band clears the head all round by 1 to 8 mm, and the liner's top touches the crown region."""
    hp = np.zeros(3)
    pos, _ = K.seated_pose(hp)
    for z, hw, xf, xb in K.HEAD:
        up = K.RISE + z - pos[2]
        if up < 0 or up > 0.009:
            continue
        for p in K.head_ring(z, hw, xf, xb, n=48):
            q = p - pos
            inside = (q[0] / (K.A_IN - 0.004)) ** 2 + (q[1] / (K.B_IN - 0.0025)) ** 2
            assert inside < 1.0


# -- the buckle -------------------------------------------------------------------------------------------------------------
def mated(shift=(0.0, 0.0, 0.0), turn=0.0):
    plug = (np.zeros(3), Q0)
    socket = (np.array([K.MATE, 0.0, 0.0]) + np.array(shift), rz(180.0 + turn))
    return plug, socket


def test_mated_buckle_latches():
    (pp, pq), (sp, sq) = mated()
    m = K.mate_state(pp, pq, sp, sq)
    assert abs(m["depth"]) < 1e-9 and m["off"] < 1e-9 and m["lean"] < 1e-6
    assert K.latched(pp, pq, sp, sq, (0.0, 0.0))


def test_plug_short_of_home_is_not_latched():
    (pp, pq), (sp, sq) = mated(shift=(0.004, 0.0, 0.0))
    assert not K.latched(pp, pq, sp, sq, (0.0, 0.0))


def test_prongs_still_pressed_in_is_not_latched():
    (pp, pq), (sp, sq) = mated()
    assert not K.latched(pp, pq, sp, sq, (0.0012, 0.0))


def test_halves_side_by_side_are_not_latched():
    (pp, pq), (sp, sq) = mated(shift=(0.0, 0.012, 0.0))
    assert not K.latched(pp, pq, sp, sq, (0.0, 0.0))
    (pp, pq), (sp, sq) = mated(turn=25.0)
    assert not K.latched(pp, pq, sp, sq, (0.0, 0.0))


def test_barbs_sit_in_the_windows_when_mated():
    back, front = K.BARB_FROM, K.BARB_FROM + K.BARB_LEN + K.BARB_RAMP
    assert K.WIN[0] <= back and front <= K.WIN[1]
    assert K.PRONG_Y + K.PRONG[1] / 2 + K.BARB > K.CAV_W / 2          # the barb reaches into the side wall
    assert K.PRONG_Y + K.PRONG[1] / 2 + K.BARB - K.TRAVEL < K.CAV_W / 2   # pressed in, it passes the mouth
    assert K.TONGUE[0] <= K.CAV_D and K.PRONG[0] <= K.CAV_D and max(K.TONGUE[2], K.PRONG[2]) < K.CAV_T


def test_prong_pressed_reads_the_slide():
    side = 1.0
    rest = K.place(np.zeros(3), Q0, K.prong_origin(side))
    assert abs(K.prong_pressed(rest, np.zeros(3), Q0, side)) < 1e-9
    assert abs(K.prong_pressed(rest - np.array([0.0, 0.001, 0.0]), np.zeros(3), Q0, side) - 0.001) < 1e-9


# -- the straps -------------------------------------------------------------------------------------------------------------
def test_twist_between_measures_turn_about_the_strap():
    h = math.radians(30.0) / 2
    assert abs(K.twist_between(Q0, (math.sin(h), 0.0, 0.0, math.cos(h))) - 30.0) < 1e-6
    assert abs(K.twist_between(Q0, ry(40.0))) < 1e-6              # a bend is not a twist


def test_straps_start_untwisted_and_the_right_length():
    objs = {o.name: o for o in T.OBJECTS}
    for names, half in ((T.LEFT_LINKS, T.SOCKET), (T.RIGHT_LINKS, T.PLUG)):
        total = K.twist_between(objs[T.HELMET].quat, objs[names[0]].quat, start=K.hang_frame())
        for a, b in zip(names[:-1], names[1:]):
            total += K.twist_between(objs[a].quat, objs[b].quat)
            gap = np.linalg.norm(K.place(objs[a].pos, objs[a].quat, (K.PITCH / 2, 0, 0)) - K.place(objs[b].pos, objs[b].quat, (-K.PITCH / 2, 0, 0)))
            assert gap < 1e-6
        total += K.twist_between(objs[names[-1]].quat, objs[half].quat)
        assert abs(total) < 1.0
        end = K.place(objs[half].pos, objs[half].quat, K.strap_end(objs[half].kind))
        assert np.linalg.norm(end - K.place(objs[names[-1]].pos, objs[names[-1]].quat, (K.PITCH / 2, 0, 0))) < 1e-6
        assert objs[half].pos[2] > T.TOP                          # lying on the table, not in it


def test_strap_reaches_under_the_chin_with_a_little_slack():
    hp = T.head_pos()
    seat, _ = K.seated_pose(hp)
    chin = hp + K.chin_point() + np.array([0.0, 0.0, -0.015])
    for side in (1.0, -1.0):
        anchor = seat + K.divider(side)
        need = np.linalg.norm(anchor - chin) - K.MATE / 2 - max(K.SOCKET[0], K.PLUG_BODY[0]) / 2
        assert need < K.LINKS * K.PITCH < need + 0.06


# -- layouts ---------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("lot", ["A", "B"])
def test_layouts_load(lot):
    M = load(lot)
    names = [o.name for o in M.OBJECTS]
    assert len(names) == len(set(names)) == 5 + 2 * K.LINKS + 2
    hp, pp = M.head_pos(), M.post_pos()
    # the helmet on its stand clears the head by at least 1 cm
    pts = K.helmet_points() + M.helmet_start()[0]
    head = K.head_points() + hp
    assert np.sqrt(((pts[:, None] - head[None]) ** 2).sum(-1)).min() > 0.010
    # nothing starts inside anything else: the straps and buckle halves lie clear of the head's block and the stand
    for o in M.OBJECTS:
        if o.name.startswith(("lstrap", "rstrap", "socket", "plug", "prong")):
            for centre, half in ((hp, K.BLOCK[0] / 2), (pp, K.POST[0] / 2)):
                d = np.abs(np.asarray(o.pos[:2]) - centre[:2])
                assert max(d) > half + 0.010, o.name
            assert o.pos[2] > M.TOP
            assert abs(o.pos[1]) < 0.50                      # on the table
    load("A")


def test_probe_rig_has_no_helmet():
    M = load("A", "probe")
    assert M.HELMET not in [o.name for o in M.OBJECTS]
    load("A")
