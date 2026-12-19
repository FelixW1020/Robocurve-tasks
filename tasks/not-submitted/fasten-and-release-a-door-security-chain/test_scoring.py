"""Offline checks of the door-chain task: the scoring rule, the milestones, the geometry the scoring rests on, the
shapes, both layouts and the text limits. No simulator needed:  python -m pytest -q test_scoring.py"""

import importlib
import json
import math
import os
import pathlib
import sys

import numpy as np
import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def load(lot: str):
    os.environ["CHAIN_LOT"] = lot
    for name in ("task", "chainkit"):
        sys.modules.pop(name, None)
    return importlib.import_module("task")


T = load("A")
K = T.K


# -- the scoring rule ----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("on,opened,off,end_ok,want", [
    (False, False, False, False, 0.0), (False, False, False, True, 0.0),
    (True, False, False, False, 0.25), (True, False, False, True, 0.25),
    (True, True, False, False, 0.5), (True, True, False, True, 0.5),
    (True, True, True, False, 0.75), (True, True, True, True, 1.0),
])
def test_score_from(on, opened, off, end_ok, want):
    assert T.score_from(on, opened, off, end_ok) == want


def test_milestones_come_in_order():
    s = {}
    s = T.stage(s, 0.0, False, False, 0.0)
    assert s == {"on": False, "opened": False, "off": False}
    s = T.stage(s, 25.0, False, False, 0.095)                 # the door opened without the chain: nothing
    assert s == {"on": False, "opened": False, "off": False}
    s = T.stage(s, 0.5, True, True, 0.002)                    # chain on, door shut
    assert s == {"on": True, "opened": False, "off": False}
    s = T.stage(s, 0.5, False, False, 0.002)                  # taken off again before the door was opened: no more
    assert s == {"on": True, "opened": False, "off": False}
    s = T.stage(s, 22.0, True, True, 0.084)                   # opened against the chain
    assert s == {"on": True, "opened": True, "off": False}
    s = T.stage(s, 10.0, False, False, 0.038)                 # stud out while the door is open: not yet
    assert s == {"on": True, "opened": True, "off": False}
    s = T.stage(s, 1.0, False, False, 0.004)                  # door shut, stud out
    assert s == {"on": True, "opened": True, "off": True}


def test_chain_put_on_with_the_door_open_does_not_count():
    assert T.stage({}, 5.0, True, True, 0.019)["on"] is False


def test_opening_short_of_8_cm_does_not_count():
    s = T.stage({"on": True}, 20.0, True, True, 0.0799)
    assert s["opened"] is False
    assert T.stage({"on": True}, 21.0, True, True, 0.0801)["opened"] is True


def test_opening_with_the_stud_out_does_not_count():
    assert T.stage({"on": True}, 25.0, False, False, 0.095)["opened"] is False


@pytest.mark.parametrize("deg,parked,near,speed,spin,want", [
    (0.5, True, 0.05, 0.0, 0.0, True), (2.5, True, 0.05, 0.0, 0.0, False), (0.5, False, 0.05, 0.0, 0.0, False),
    (0.5, True, 0.029, 0.0, 0.0, False), (0.5, True, 0.05, 0.03, 0.0, False), (0.5, True, 0.05, 0.0, 0.3, False),
])
def test_end_state(deg, parked, near, speed, spin, want):
    assert T.end_state(deg, parked, near, speed, spin) is want


# -- the geometry the scoring rests on -------------------------------------------------------------------------------------
def test_door_angle_round_trip():
    for a in (0.0, 1.5, 12.0, 28.0, 60.0):
        _, q = K.door_pose(T.FRAME_POS, a)
        assert abs(K.door_angle(q) - a) < 1e-6


def test_hinge_stays_put_and_latch_edge_swings_toward_the_robot():
    pin = T.FRAME_POS + [0.0, K.HINGE_Y, K.DOOR_C[2]]
    for a in (0.0, 20.0):
        pos, q = K.door_pose(T.FRAME_POS, a)
        assert np.allclose(K.place(pos, q, (-K.TH / 2, K.DW / 2, 0.0)), pin, atol=1e-9)
    pos, q = K.door_pose(T.FRAME_POS, 20.0)
    edge = K.place(pos, q, (-K.TH / 2, -K.DW / 2, 0.0))
    assert edge[0] < T.FRAME_POS[0] - 0.05
    shut = K.place(*K.door_pose(T.FRAME_POS, 0.0), (-K.TH / 2, -K.DW / 2, 0.0))
    assert abs(np.linalg.norm(edge - shut) - K.edge_travel(20.0)) < 1e-9


def test_edge_travel_at_the_threshold():
    assert K.edge_travel(21.0) > T.OPEN_EDGE > K.edge_travel(20.5)


def test_seated_stud_reads_back():
    for a in (0.0, 17.0):
        dp, dq = K.door_pose(T.FRAME_POS, a)
        for u in (0.0, 0.009, 0.011, 0.040, K.U_SLOT - K.NECK_D / 2):
            sp, sq = K.stud_seat(dp, dq, u)
            uu, v, w, tilt = K.stud_in_plate(sp, sq, dp, dq)
            assert abs(uu - u) < 1e-9 and abs(v) < 1e-9 and abs(w - K.STUD_D) < 1e-9 and tilt < 1e-4
            assert K.in_track(uu, v, w)
            assert K.fastened(uu, v, w) is (u >= K.FAST_U)


def test_stud_in_front_of_the_plate_is_not_in_the_track():
    dp, dq = K.door_pose(T.FRAME_POS, 0.0)
    sp, sq = K.stud_seat(dp, dq, 0.030, K.STUD_D + 0.004)      # head still in front of the sheet
    assert not K.in_track(*K.stud_in_plate(sp, sq, dp, dq)[:3])
    sp, sq = K.stud_seat(dp, dq, -0.006)                        # beyond the keyhole
    assert not K.in_track(*K.stud_in_plate(sp, sq, dp, dq)[:3])
    sp, sq = K.stud_seat(dp, dq, K.U_SLOT + 0.002)              # beyond the slot's end
    assert not K.in_track(*K.stud_in_plate(sp, sq, dp, dq)[:3])


def test_seated_head_is_behind_the_sheet_and_clear_of_the_door():
    head_out = K.STUD_D - K.NECK_L                 # the head's outer face, off the door
    head_in = head_out - K.HEAD_T
    assert head_out <= K.CH - K.SH + 1e-9 and head_in >= 0.0005
    assert K.HEAD_D < K.KD and K.NECK_D < K.SW < K.HEAD_D and K.DISC_D > K.KD


def test_parked_stud():
    sp, sq = K.park_pose(T.FRAME_POS)
    dy, dz, w = K.stud_in_holder(sp, T.FRAME_POS)
    assert K.parked(dy, dz, w)
    assert abs(dy) < 1e-9 and abs(dz + K.PARK_DROP) < 0.0005
    assert not K.parked(dy, dz, w + 0.006)                       # in front of the holder
    assert not K.parked(dy + 0.006, dz, w)                       # beside the hole
    dp, dq = K.door_pose(T.FRAME_POS, 0.0)
    assert not K.in_track(*K.stud_in_plate(sp, sq, dp, dq)[:3])  # parked is not "on"
    seat, _ = K.stud_seat(dp, dq, 0.03)
    assert not K.parked(*K.stud_in_holder(seat, T.FRAME_POS))    # and on the plate is not parked


def test_chain_lengths_and_start():
    sp, sq = K.park_pose(T.FRAME_POS)
    eye = K.place(sp, sq, (K.EYE_X, 0.0, 0.0))
    pts = K.hang(T.FRAME_POS + K.ANCHOR, eye)
    assert np.allclose(np.linalg.norm(np.diff(pts, axis=0), axis=1), K.PITCH, atol=2e-6)
    assert np.allclose(pts[0], T.FRAME_POS + K.ANCHOR) and np.allclose(pts[-1], eye)
    assert pts[:, 2].min() - T.TOP > 0.020                       # the loop hangs clear of the table
    assert abs(K.LINKS * K.PITCH - K.CHAIN_L) < 1e-12
    poses = K.chain_start(T.FRAME_POS)
    assert len(poses) == K.LINKS == len(T.LINKS)
    for (pos, quat), a, b in zip(poses, pts[:-1], pts[1:]):
        assert np.allclose(K.place(pos, quat, (-K.PITCH / 2, 0, 0)), a, atol=1e-9)
        assert np.allclose(K.place(pos, quat, (K.PITCH / 2, 0, 0)), b, atol=1e-9)


def test_chain_reaches_the_keyhole_and_stops_the_door():
    dp, dq = K.door_pose(T.FRAME_POS, 0.0)
    sp, sq = K.stud_seat(dp, dq, 0.0)
    assert K.chain_reach(sp, sq, T.FRAME_POS) < K.CHAIN_L - 0.010          # slack to spare at the keyhole
    u_end = K.U_SLOT - K.NECK_D / 2
    taut = None
    for tenth in range(0, 600):
        dp, dq = K.door_pose(T.FRAME_POS, tenth / 10)
        sp, sq = K.stud_seat(dp, dq, u_end)
        if K.chain_reach(sp, sq, T.FRAME_POS) >= K.CHAIN_L:
            taut = tenth / 10
            break
    assert taut is not None and 24.0 < taut < 32.0
    assert K.edge_travel(taut) > T.OPEN_EDGE + 0.015                         # the chain lets the door open past 8 cm


# -- shapes -------------------------------------------------------------------------------------------------------------
def test_shapes_have_positive_sizes():
    for b in K.frame_boards() + K.door_boards() + K.stud_boards():
        assert all(s > 0 for s in b[2]), b


def test_plate_and_holder_sizes_are_the_sourced_ones():
    assert abs(K.PL - 3.375 * 0.0254) < 6e-5 and abs(K.PW - (1 + 7 / 16) * 0.0254) < 6e-5
    assert abs(K.HOLD_H - (1 + 10 / 16) * 0.0254) < 6e-5 and abs(K.HOLD_W - 0.75 * 0.0254) < 6e-5
    assert abs(K.CHAIN_L - 4.75 * 0.0254) < 6e-5
    boards = {b[0]: b for b in K.door_boards()}
    ys = [c[1] + s * z[1] / 2 for _, c, z in (boards["flange_lo"],) for s in (-1, 1)]
    assert abs((ys[1] - ys[0]) - K.PL) < 1e-9
    zs = [boards["flange_lo"][1][2] - boards["flange_lo"][2][2] / 2, boards["flange_hi"][1][2] + boards["flange_hi"][2][2] / 2]
    assert abs((zs[1] - zs[0]) - K.PW) < 1e-9


def test_slot_and_keyhole_openings():
    boards = {b[0]: b for b in K.door_boards()}
    gap = (boards["rail_hi"][1][2] - boards["rail_hi"][2][2] / 2) - (boards["rail_lo"][1][2] + boards["rail_lo"][2][2] / 2)
    assert abs(gap - K.SW) < 1e-9
    key = (boards["key_hi"][1][2] - boards["key_hi"][2][2] / 2) - (boards["key_lo"][1][2] + boards["key_lo"][2][2] / 2)
    assert abs(key - K.KD) < 1e-9 and abs(boards["key_hi"][2][1] - K.KD) < 1e-9
    assert abs(boards["key_hi"][1][1] - K.plate_point(0.0)[1]) < 1e-9
    end = boards["rail_hi"][1][1] - boards["rail_hi"][2][1] / 2
    assert abs(end - K.plate_point(K.U_SLOT)[1]) < 1e-9


def test_holder_keyhole():
    boards = {b[0]: b for b in K.frame_boards()}
    zc = K.HOLE[2]
    wide = (boards["hat_r"][1][1] - boards["hat_r"][2][1] / 2) - (boards["hat_l"][1][1] + boards["hat_l"][2][1] / 2)
    assert abs(wide - K.KD) < 1e-9
    assert abs((boards["hat_hi"][1][2] - boards["hat_hi"][2][2] / 2) - (zc + K.KD / 2)) < 1e-9          # the hole's top
    assert abs((boards["cheek_l"][1][2] + boards["cheek_l"][2][2] / 2) - (zc - K.KD / 2)) < 1e-9        # the hole's bottom
    slot = (boards["cheek_r"][1][1] - boards["cheek_r"][2][1] / 2) - (boards["cheek_l"][1][1] + boards["cheek_l"][2][1] / 2)
    assert abs(slot - K.SW) < 1e-9
    assert abs((boards["hat_lo"][1][2] + boards["hat_lo"][2][2] / 2) - (zc - K.KD / 2 - K.PARK_SLOT)) < 1e-9
    top = boards["hold_hi"][1][2] + boards["hold_hi"][2][2] / 2
    bottom = boards["hold_lo"][1][2] - boards["hold_lo"][2][2] / 2
    assert abs((top - bottom) - K.HOLD_H) < 1e-9 and abs(boards["hold_hi"][2][1] - K.HOLD_W) < 1e-9


def test_stud_discs_are_round_to_a_twelfth():
    for tag, dia in (("head", K.HEAD_D), ("disc", K.DISC_D)):
        boxes = [b for b in K.stud_boards() if b[0].startswith(tag)]
        assert len(boxes) == 3 and sorted(b[3] for b in boxes) == [0.0, 60.0, 120.0]
        for b in boxes:
            assert abs(b[2][1] - dia) < 1e-12
            assert abs(math.hypot(b[2][1], b[2][2]) / 2 - dia / 2 / math.cos(math.radians(15))) < 1e-12


# -- layouts and objects -----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("lot", ["A", "B"])
def test_layouts(lot):
    t = load(lot)
    k = t.K
    names = [o.name for o in t.OBJECTS]
    assert len(names) == len(set(names)) == 3 + k.LINKS
    by = {o.name: o for o in t.OBJECTS}
    assert by[t.STUD].mass == k.STUD_MASS and by[t.DOOR].mass == k.DOOR_MASS
    assert by[t.LINKS[0]].before == t.FRAME and by[t.LINKS[-1]].after == t.STUD
    assert all(by[t.LINKS[i]].before == t.LINKS[i - 1] for i in range(1, k.LINKS))
    assert np.allclose(by[t.DOOR].pos, k.door_pose(t.FRAME_POS, 0.0)[0])
    assert np.allclose(by[t.STUD].pos, k.park_pose(t.FRAME_POS)[0])
    # the whole section stands on the table within the arms' reach
    assert 0.30 < t.FRAME_POS[0] < 0.40 and abs(t.FRAME_POS[2] - t.TOP) < 1e-12
    load("A")


def test_layouts_differ():
    a, b = load("A").FRAME_POS.copy(), load("B").FRAME_POS.copy()
    load("A")
    assert np.linalg.norm(a - b) > 0.02


# -- the text ------------------------------------------------------------------------------------------------------------
def test_task_json_limits():
    path = HERE / "task.json"
    if not path.exists():
        pytest.skip("task.json not written yet")
    d = json.loads(path.read_text())
    for key in ("title", "category", "instruction", "setup", "scoring", "run_limit", "fidelity", "scores"):
        assert d.get(key), key
    assert len(d["title"]) <= 120 and len(d["context"]) <= 1000 and len(d["fidelity"]) <= 500 and len(d["scores"]) <= 300
    assert d["instruction"] == T.INSTRUCTION
    assert d["category"] in ("Impact on jobs", "Impact on AI timelines", "Safety and alignment", "Societal relatability", "Other")
    text = json.dumps(d).lower()
    for brand in ("ives", "allegion", "schlage"):
        assert brand not in text
