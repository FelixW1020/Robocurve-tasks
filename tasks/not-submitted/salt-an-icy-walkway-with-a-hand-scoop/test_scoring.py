"""Offline checks of the walkway-salting task: the scoring rule, the counting, the shapes and both layouts.

    python -m pytest -q test_scoring.py        (needs yam_arena importable; no simulator is started)
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def load(lot: str):
    from yam_arena import task_file

    os.environ["SALT_LOT"] = lot
    sys.modules.pop("task", None)
    return task_file.load(str(HERE / "task.py")).module


@pytest.fixture(params=["A", "B"])
def T(request):
    return load(request.param)


@pytest.fixture
def A():
    return load("A")


EVEN = [4] * 8


# -- the scoring rule ------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("cells, turf, stray, back, clear, still, want", [
    (EVEN, 0, 0, True, True, True, 1.0),
    ([2] * 8, 2, 3, True, True, True, 1.0),                  # the thinnest scatter that counts, at every allowance
    ([10, 6, 5, 5, 5, 5, 5, 5], 0, 0, True, True, True, 1.0),  # 46 on the walk: exactly the cap
    ([10, 6, 6, 5, 5, 5, 5, 5], 0, 0, True, True, True, 0.75),  # 47: over the cap
    ([8] * 8, 0, 0, True, True, True, 0.75),                 # right pattern, 64 grains: too much
    ([10] * 8, 0, 0, True, True, True, 0.0),                 # the scoop emptied, however evenly
    ([9, 9, 9, 9, 9, 9, 8, 8], 0, 0, True, True, True, 0.0),   # 70 on the walk
    ([9, 9, 9, 9, 9, 8, 8, 8], 0, 0, True, True, True, 0.75),  # 69
    (EVEN, 3, 0, True, True, True, 0.75),                    # three grains on the grass
    (EVEN, 0, 4, True, True, True, 0.75),                    # four on the table
    (EVEN, 0, 0, False, True, True, 0.75),                   # scoop not back on the bricks
    (EVEN, 0, 0, True, False, True, 0.75),                   # a gripper still on it
    (EVEN, 0, 0, True, True, False, 0.75),                   # grains still moving
    ([11, 4, 4, 4, 4, 4, 4, 4], 0, 0, True, True, True, 0.5),  # one square too thick
    ([20, 2, 2, 2, 2, 2, 2, 2], 0, 0, True, True, True, 0.5),
    ([1, 4, 4, 4, 4, 4, 4, 4], 0, 0, True, True, True, 0.25),  # one square missed
    ([4, 4, 4, 4, 0, 0, 0, 0], 0, 0, True, True, True, 0.25),  # the near row only
    ([0, 0, 4, 4, 0, 0, 4, 4], 0, 0, True, True, True, 0.25),  # one stone only
    ([4, 4, 4, 1, 1, 1, 1, 1], 0, 0, True, True, True, 0.0),   # three squares
    ([0] * 8, 0, 0, True, True, True, 0.0),                  # nothing done
    ([21, 4, 4, 4, 4, 4, 4, 4], 0, 0, True, True, True, 0.0),  # a pile
    ([0, 0, 0, 0, 0, 80, 0, 0], 0, 0, True, True, True, 0.0),  # the scoop emptied in one place
    (EVEN, 12, 9, True, True, True, 0.0),                    # 21 thrown off the walk
    (EVEN, 20, 0, True, True, True, 0.75),
])
def test_score_ladder(A, cells, turf, stray, back, clear, still, want):
    assert A.score_from(cells, turf, stray, back, clear, still) == want


def test_start_scores_nothing(T):
    pos, quat = T.scoop_start()
    cells, turf, held, stray = T.tally([T.grain_start(k) for k in range(T.COUNT)], pos, quat)
    assert cells == [0] * 8 and turf == 0 and stray == 0 and held == T.COUNT
    assert T.score_from(cells, turf, stray, True, True, True) == 0.0


def test_numbers_follow_the_rate(A):
    area_sqft = (2 * A.STONE) * A.STONE / 0.09290304
    grams = 453.59237 * area_sqft / 250.0                 # "about 1 pound of salt per 250 square feet"
    assert A.CAP == int(grams / (1000 * A.K.GRAIN_MASS))    # the cap in whole grains
    assert 6.0 < grams < 6.6
    spacing = math.sqrt(2 * A.STONE * A.STONE / A.CAP)
    assert 0.0762 <= spacing <= 0.09                      # about three inches apart at the cap
    assert A.COUNT * A.K.GRAIN_MASS * 1000 > 1.5 * grams    # the scoop holds far more than the walk needs
    assert A.CELL_MIN * 8 < A.CAP and A.CELL_MAX < A.PILE
    assert A.OVER == int(1.5 * A.CAP) and A.OVER < A.COUNT          # emptying the scoop on the walk is a void


# -- where a grain counts ----------------------------------------------------------------------------------------------
def test_cells_tile_the_walk(T):
    z = T.TOP + T.STONE_T + T.K.GRAIN / 2
    seen = set()
    for ix in range(2):
        for iy in range(4):
            x = T.X0 + (ix + 0.5) * T.CELL
            y = T.Y0 - T.STONE + (iy + 0.5) * T.CELL
            c = T.cell_of((x, y, z))
            assert c == 4 * ix + iy
            seen.add(c)
    assert seen == set(range(8))
    assert T.cell_of((T.X0 - 0.01, T.Y0, z)) is None
    assert T.cell_of((T.X0 + T.STONE + 0.01, T.Y0, z)) is None
    assert T.cell_of((T.X0 + 0.1, T.Y0 + T.STONE + 0.01, z)) is None
    assert T.cell_of((T.X0 + 0.1, T.Y0, z + 0.05)) is None       # in the air, or in a scoop held over the walk


def test_turf_is_beside_the_walk_and_counts(T):
    (tx, ty), (tw, tl) = T.turf_box()
    z = T.TOP + T.TURF_T + T.K.GRAIN / 2
    assert T.on_turf((tx, ty, z)) and T.cell_of((tx, ty, z)) is None
    assert not T.on_turf((T.X0 + 0.1, T.Y0 + 0.1, T.TOP + T.STONE_T + 0.002))
    # the strip touches the walk's edge
    if T.TURF_SIDE == "far":
        assert abs((tx - tw / 2) - (T.X0 + T.STONE)) < 1e-9
    else:
        assert abs((ty + tl / 2) - (T.Y0 - T.STONE)) < 1e-9


def test_tally_sorts_grains(T):
    pos, quat = T.scoop_start()
    zs = T.TOP + T.STONE_T + T.K.GRAIN / 2
    (tx, ty), _ = T.turf_box()
    grains = [(T.X0 + 0.05, T.Y0 + 0.05, zs), (T.X0 + 0.05, T.Y0 + 0.06, zs), (T.X0 + 0.35, T.Y0 - 0.30, zs),
              (tx, ty, T.TOP + T.TURF_T + 0.002), (T.X0 - 0.20, T.Y0 + 0.30, T.TOP + 0.002), T.grain_start(0)]
    cells, turf, held, stray = T.tally(grains, pos, quat)
    assert sum(cells) == 3 and cells[2] == 2 and turf == 1 and stray == 1 and held == 1


def test_grain_in_a_scoop_over_the_walk_is_not_on_the_walk(T):
    pos = np.array([T.X0 + 0.10, T.Y0 + 0.10, T.TOP + T.STONE_T + 0.12])
    quat = (0.0, 0.0, 0.0, 1.0)
    grain = T.K.place(pos, quat, T.K.grain_grid(T.COUNT)[5])
    cells, turf, held, stray = T.tally([grain], pos, quat)
    assert held == 1 and sum(cells) == 0


# -- the scoop back on the bricks ---------------------------------------------------------------------------------------
def test_scoop_back(T):
    pos, quat = T.scoop_start()
    low = T.BRICK[2]
    assert T.scoop_back(pos, quat, low, 0.0)
    assert not T.scoop_back(pos + [0.04, 0.0, 0.0], quat, low, 0.0)          # 4 cm from its place
    assert not T.scoop_back(pos, quat, low + 0.02, 0.0)                      # held 2 cm up
    assert not T.scoop_back(pos, quat, T.STONE_T, 0.0)                       # lying on the walk
    assert not T.scoop_back(pos, quat, low, 0.05)                            # moving
    tipped = (0.0, math.sin(math.radians(10.0)), 0.0, math.cos(math.radians(10.0)))   # 20 degrees about y
    assert not T.scoop_back(pos, tipped, low, 0.0)


# -- shapes ------------------------------------------------------------------------------------------------------------
def test_scoop_matches_the_makers_sizes(A):
    K = A.K
    assert abs(K.S_LEN - 0.183) < 1e-9 and abs(K.BOWL_L - 0.121) < 1e-9 and abs(K.BOWL_W - 0.060) < 1e-9
    assert abs(K.HANDLE_L + K.BOWL_L - K.S_LEN) < 1e-9
    boards = {tag: (np.array(c), np.array(s)) for tag, c, s in K.scoop_boards()}
    lo = np.min([c - s / 2 for c, s in boards.values()], axis=0)
    hi = np.max([c + s / 2 for c, s in boards.values()], axis=0)
    assert abs((hi[0] - lo[0]) - K.S_LEN) < 1e-9 and abs((hi[1] - lo[1]) - K.BOWL_W) < 1e-9
    assert abs((hi[2] - lo[2]) - K.S_H) < 1e-9
    # open at the lip: nothing stands across the front of the floor
    floor_c, floor_s = boards["floor"]
    assert abs(floor_c[0] + floor_s[0] / 2 - K.LIP_X) < 1e-9
    assert all(tag in ("floor",) or c[0] + s[0] / 2 <= K.LIP_X + 1e-9 for tag, (c, s) in boards.items())
    assert not any(tag.startswith("front") for tag in boards)


def test_grains_start_inside_the_bowl_apart(T):
    K = T.K
    pts = np.array(K.grain_grid(T.COUNT))
    assert len(pts) == T.COUNT
    assert pts[:, 0].min() - K.GRAIN / 2 > K.BACK_X + K.WALL and pts[:, 0].max() + K.GRAIN / 2 < K.LIP_X - 0.03
    assert np.abs(pts[:, 1]).max() + K.GRAIN / 2 < K.BOWL_W / 2 - K.WALL
    d = np.linalg.norm(pts[:, None, :] - pts[None, :, :], axis=2) + np.eye(len(pts))
    assert d.min() > K.GRAIN * 1.2                         # no two cubes overlap even when turned
    pos, quat = T.scoop_start()
    assert all(K.in_scoop(T.grain_start(k), pos, quat) for k in range(T.COUNT))


def test_scoop_rests_on_the_bricks_with_its_handle_overhanging(T):
    K = T.K
    pos, _ = T.scoop_start()
    under = pos[2] - K.AXIS_UP - T.TOP
    assert 0.0 <= under - T.BRICK[2] <= 0.001
    near_edge = T.REST_XY[0] - T.BRICK[0] / 2
    far_edge = T.REST_XY[0] + T.BRICK[0] / 2
    assert far_edge <= T.X0 - 0.002                                  # the bricks stand in front of the walk
    assert pos[0] - K.GRIP < near_edge - 0.03                        # at least 3 cm of handle overhangs
    # the scoop's weight is over the bricks: the middle of its floor is
    assert near_edge < pos[0] + (K.BACK_X + K.LIP_X) / 2 - 0.02 < far_edge


def test_objects_and_names(T):
    names = [o.name for o in T.OBJECTS]
    assert len(names) == len(set(names)) == 5 + T.COUNT
    fixed = [o for o in T.OBJECTS if o.mass is None]
    assert sorted(o.name for o in fixed) == sorted([*T.STONES, T.TURF, T.REST])
    for o in T.OBJECTS:
        assert o.name.isidentifier()
    # everything stands on the table, inside it
    for o in fixed:
        assert abs(o.pos[2] - o.size[2] / 2 - T.TOP) < 1e-9
        assert -0.19 <= o.pos[0] - o.size[0] / 2 and o.pos[0] + o.size[0] / 2 <= 0.91
        assert abs(o.pos[1]) + o.size[1] / 2 <= 0.65


def test_layouts_differ():
    a, b = load("A"), load("B")
    assert (a.X0, a.Y0) != (b.X0, b.Y0) and a.TURF_SIDE != b.TURF_SIDE
    assert a.COUNT == b.COUNT and a.CAP == b.CAP


# -- task.json -----------------------------------------------------------------------------------------------------------
def test_task_json(A):
    path = HERE / "task.json"
    if not path.exists():
        pytest.skip("task.json not written yet")
    j = json.loads(path.read_text())
    for key in ("title", "category", "instruction", "setup", "scoring", "run_limit", "fidelity", "scores"):
        assert j.get(key), key
    assert j["instruction"] == A.INSTRUCTION
    assert len(j["title"]) <= 120 and len(j["fidelity"]) <= 500 and len(j.get("context", "")) <= 1000 and len(j["scores"]) <= 300
    assert j["category"] == "Impact on jobs"
