"""Tests for coverage.py. Run from the project folder with:  python -m pytest

Grids are drawn as pictures so the expected answer can be checked by eye:
"X" = depleted, "." = healthy. Most use the 3 x 4 grid from test_grid.py:

    col:   0   1   2   3
  row 0    .   .   .   .
  row 1    .   .   .   .
  row 2    .   .   .   .

Rule being tested: a depleted site is covered if at least half of its
in-grid neighbors are healthy. Healthy neighbors needed, by site type
(notes/model_plan_v1.md): interior 2 of 4, edge 2 of 3, corner 1 of 2.
"""

import itertools

import pytest

from coverage import classify_depleted_sites, healthy_neighbor_proportion, is_covered
from depletion import choose_random_sites, deplete_sites
from grid import DEPLETED, HEALTHY, get_neighbors, make_grid


def grid_from_picture(lines):
    """Test helper: build a grid from strings, "X" = depleted, "." = healthy."""
    return [[DEPLETED if ch == "X" else HEALTHY for ch in line] for line in lines]


# ---------- grid_from_picture (check the helper itself) ----------

def test_grid_from_picture_builds_right_grid():
    grid = grid_from_picture(["X.", ".."])
    assert grid == [[DEPLETED, HEALTHY], [HEALTHY, HEALTHY]]


# ---------- healthy_neighbor_proportion ----------

def test_proportion_interior_two_of_four():
    # (1, 1) neighbors: up (0,1) X, down (2,1) X, left (1,0) ., right (1,2) .
    grid = grid_from_picture([".X..",
                              ".X..",
                              ".X.."])
    assert healthy_neighbor_proportion(grid, 1, 1) == 0.5


def test_proportion_edge_values():
    # (0, 2) top edge, neighbors (1,2), (0,1), (0,3).
    grid = grid_from_picture(["..X.",
                              "....",
                              "...."])
    assert healthy_neighbor_proportion(grid, 0, 2) == 1.0     # 3 of 3
    grid[0][1] = DEPLETED
    assert healthy_neighbor_proportion(grid, 0, 2) == 2 / 3   # 2 of 3
    grid[1][2] = DEPLETED
    assert healthy_neighbor_proportion(grid, 0, 2) == 1 / 3   # 1 of 3


def test_proportion_corner_values():
    # (0, 0) corner, neighbors (1,0), (0,1).
    grid = grid_from_picture(["XX..",
                              "....",
                              "...."])
    assert healthy_neighbor_proportion(grid, 0, 0) == 0.5     # 1 of 2
    grid[1][0] = DEPLETED
    assert healthy_neighbor_proportion(grid, 0, 0) == 0.0     # 0 of 2


def test_proportion_ignores_the_site_itself_and_diagonals():
    # (1, 1) is depleted and all 4 diagonals are depleted, but its
    # up/down/left/right neighbors are healthy, so the answer is 4 of 4.
    grid = grid_from_picture(["X.X.",
                              ".X..",
                              "X.X."])
    assert healthy_neighbor_proportion(grid, 1, 1) == 1.0


def test_proportion_no_neighbors_raises():
    with pytest.raises(ValueError):
        healthy_neighbor_proportion(grid_from_picture(["X"]), 0, 0)


# ---------- is_covered: the cutoff, for each site type ----------

def test_interior_two_of_four_is_covered():
    # Exactly at the cutoff (0.5): covered, because the rule is "at least half".
    grid = grid_from_picture([".X..",
                              ".X..",
                              ".X.."])
    assert is_covered(grid, 1, 1)


def test_interior_one_of_four_is_uncovered():
    grid = grid_from_picture([".X..",
                              "XX..",
                              ".X.."])
    assert not is_covered(grid, 1, 1)


def test_edge_two_of_three_is_covered():
    grid = grid_from_picture([".XX.",
                              "....",
                              "...."])
    assert is_covered(grid, 0, 2)


def test_edge_one_of_three_is_uncovered():
    grid = grid_from_picture([".XX.",
                              "..X.",
                              "...."])
    assert not is_covered(grid, 0, 2)


def test_corner_one_of_two_is_covered():
    grid = grid_from_picture(["XX..",
                              "....",
                              "...."])
    assert is_covered(grid, 0, 0)


def test_corner_zero_of_two_is_uncovered():
    grid = grid_from_picture(["XX..",
                              "X...",
                              "...."])
    assert not is_covered(grid, 0, 0)


@pytest.mark.parametrize("row, col, needed", [
    (1, 1, 2),   # interior: 2 of 4
    (1, 2, 2),   # second interior site
    (0, 2, 2),   # top edge: 2 of 3
    (2, 1, 2),   # bottom edge
    (1, 0, 2),   # left edge
    (1, 3, 2),   # right edge
    (0, 0, 1),   # corner: 1 of 2
    (2, 3, 1),   # opposite corner
])
def test_every_neighbor_pattern_matches_the_plan_table(row, col, needed):
    # Try every healthy/depleted combination of the site's neighbors and
    # compare to the "healthy neighbors needed" table, worked out by hand.
    neighbors = get_neighbors(make_grid(3, 4), row, col)
    for pattern in itertools.product([HEALTHY, DEPLETED], repeat=len(neighbors)):
        grid = make_grid(3, 4)
        grid[row][col] = DEPLETED
        for (r, c), state in zip(neighbors, pattern):
            grid[r][c] = state
        n_healthy = list(pattern).count(HEALTHY)
        assert is_covered(grid, row, col) == (n_healthy >= needed), pattern


# ---------- is_covered: edge cases ----------

def test_single_site_grid_is_uncovered():
    # No neighbors at all, so nothing can cover it (spec silent; our choice).
    assert not is_covered(grid_from_picture(["X"]), 0, 0)


def test_is_covered_on_healthy_site_raises():
    with pytest.raises(ValueError):
        is_covered(make_grid(3, 4), 1, 1)


def test_is_covered_off_grid_raises():
    # (-1, 0) must not be read as the bottom row (Python's grid[-1]).
    grid = grid_from_picture(["....",
                              "....",
                              "X..."])
    with pytest.raises(ValueError):
        is_covered(grid, -1, 0)
    with pytest.raises(ValueError):
        is_covered(grid, 3, 0)


# ---------- classify_depleted_sites ----------

def test_classify_mixed_grid_worked_by_hand():
    #   col: 0 1 2 3
    #  row 0 X X . .   (0,0) corner, 0 of 2 healthy -> uncovered
    #  row 1 X . X .   (0,1) edge,   2 of 3         -> covered
    #  row 2 . . X X   (1,0) edge,   2 of 3         -> covered
    #                  (1,2) interior, 3 of 4       -> covered
    #                  (2,2) edge,   1 of 3         -> uncovered
    #                  (2,3) corner, 1 of 2         -> covered
    grid = grid_from_picture(["XX..",
                              "X.X.",
                              "..XX"])
    covered, uncovered = classify_depleted_sites(grid)
    assert covered == [(0, 1), (1, 0), (1, 2), (2, 3)]
    assert uncovered == [(0, 0), (2, 2)]


def test_classify_no_depletion_gives_empty_lists():
    assert classify_depleted_sites(make_grid(3, 4)) == ([], [])


def test_classify_all_depleted_gives_all_uncovered():
    grid = grid_from_picture(["XXXX", "XXXX", "XXXX"])
    covered, uncovered = classify_depleted_sites(grid)
    assert covered == []
    assert len(uncovered) == 12


def test_classify_checkerboard_gives_all_covered():
    # Every depleted site's neighbors are all healthy.
    grid = grid_from_picture(["X.X.",
                              ".X.X",
                              "X.X."])
    covered, uncovered = classify_depleted_sites(grid)
    assert len(covered) == 6
    assert uncovered == []


def test_classify_does_not_change_grid():
    grid = grid_from_picture(["XX..", "X.X.", "..XX"])
    classify_depleted_sites(grid)
    assert grid == grid_from_picture(["XX..", "X.X.", "..XX"])


def test_classify_splits_depleted_sites_exactly_once():
    # On the real grid: every depleted site is in exactly one list,
    # and no healthy site is in either.
    grid = make_grid(40, 40)
    deplete_sites(grid, choose_random_sites(grid, 0.31, seed=5))
    covered, uncovered = classify_depleted_sites(grid)
    assert len(covered) + len(uncovered) == 496
    assert set(covered).isdisjoint(uncovered)
    for row, col in covered + uncovered:
        assert grid[row][col] == DEPLETED


# ---------- whole 40 x 40 grid vs. the plan's hand calculation ----------

@pytest.mark.parametrize("d, expected, tolerance", [
    # Expected sclerotic fraction from notes/model_plan_v1.md, section 6:
    # d * (1444*(4d^3(1-d) + d^4) + 152*(3d^2(1-d) + d^3) + 4*d^2) / 1600.
    # Tolerance is about 5 standard errors of the mean over 100 seeds.
    (0.15, 0.0025, 0.0007),
    (0.31, 0.0324, 0.0025),
    (0.53, 0.1994, 0.004),
])
def test_average_uncovered_fraction_matches_formula(d, expected, tolerance):
    total = 0
    for seed in range(100):
        grid = make_grid(40, 40)
        deplete_sites(grid, choose_random_sites(grid, d, seed))
        total += len(classify_depleted_sites(grid)[1]) / 1600
    assert abs(total / 100 - expected) < tolerance
