"""Tests for grid.py. Run from the project folder with:  python -m pytest

Most tests use a small 3 x 4 grid (3 rows, 4 columns) so the answers can be
checked by hand. Because it is not square, swapping row and col gives a
different (wrong) answer that the tests will catch.

    col:   0   1   2   3
  row 0    .   .   .   .
  row 1    .   .   .   .
  row 2    .   .   .   .
"""

import pytest

from grid import DEPLETED, HEALTHY, get_neighbors, is_in_grid, make_grid


# ---------- make_grid ----------

def test_make_grid_default_is_40_by_40():
    grid = make_grid()
    assert len(grid) == 40
    for row in grid:
        assert len(row) == 40


def test_make_grid_non_square_has_right_shape():
    grid = make_grid(3, 4)
    assert len(grid) == 3          # 3 rows
    for row in grid:
        assert len(row) == 4       # 4 columns in each row


def test_make_grid_all_sites_start_healthy():
    grid = make_grid(3, 4)
    for row in grid:
        for state in row:
            assert state == HEALTHY


def test_make_grid_one_by_one():
    assert make_grid(1, 1) == [[HEALTHY]]


def test_make_grid_changing_one_site_changes_only_that_site():
    # Catches the [[HEALTHY] * n] * m bug, where every row is the same list.
    grid = make_grid(3, 4)
    grid[1][2] = DEPLETED
    for row in range(3):
        for col in range(4):
            if (row, col) == (1, 2):
                assert grid[row][col] == DEPLETED
            else:
                assert grid[row][col] == HEALTHY


def test_make_grid_rejects_zero_size():
    with pytest.raises(ValueError):
        make_grid(0, 4)
    with pytest.raises(ValueError):
        make_grid(3, 0)


# ---------- is_in_grid ----------

def test_is_in_grid_inside_sites():
    grid = make_grid(3, 4)
    assert is_in_grid(grid, 0, 0)      # top-left corner
    assert is_in_grid(grid, 2, 3)      # bottom-right corner (last valid site)
    assert is_in_grid(grid, 1, 2)      # interior


def test_is_in_grid_negative_is_outside():
    # Important: Python lists accept grid[-1], so this must be checked explicitly.
    grid = make_grid(3, 4)
    assert not is_in_grid(grid, -1, 0)
    assert not is_in_grid(grid, 0, -1)


def test_is_in_grid_one_past_the_end_is_outside():
    grid = make_grid(3, 4)
    assert not is_in_grid(grid, 3, 0)  # row 3 does not exist (rows 0-2)
    assert not is_in_grid(grid, 0, 4)  # col 4 does not exist (cols 0-3)


def test_is_in_grid_uses_rows_and_cols_correctly():
    # (0, 3) is valid but (3, 0) is not. A row/col mix-up would get one wrong.
    grid = make_grid(3, 4)
    assert is_in_grid(grid, 0, 3)
    assert not is_in_grid(grid, 3, 0)


# ---------- get_neighbors: the three cases asked for ----------

def test_neighbors_interior_site():
    grid = make_grid(3, 4)
    # (1, 1): up (0,1), down (2,1), left (1,0), right (1,2)
    assert get_neighbors(grid, 1, 1) == [(0, 1), (2, 1), (1, 0), (1, 2)]


def test_neighbors_second_interior_site():
    # A different interior site, so a hardcoded answer would fail.
    grid = make_grid(3, 4)
    assert get_neighbors(grid, 1, 2) == [(0, 2), (2, 2), (1, 1), (1, 3)]


def test_neighbors_edge_site():
    grid = make_grid(3, 4)
    # (0, 2) is on the top edge: no "up" neighbor.
    assert get_neighbors(grid, 0, 2) == [(1, 2), (0, 1), (0, 3)]


def test_neighbors_corner_site():
    grid = make_grid(3, 4)
    # (0, 0) top-left: only down and right.
    assert get_neighbors(grid, 0, 0) == [(1, 0), (0, 1)]


# ---------- get_neighbors: every edge and every corner ----------

def test_neighbors_each_edge():
    grid = make_grid(3, 4)
    assert get_neighbors(grid, 2, 1) == [(1, 1), (2, 0), (2, 2)]  # bottom: no down
    assert get_neighbors(grid, 1, 0) == [(0, 0), (2, 0), (1, 1)]  # left: no left
    assert get_neighbors(grid, 1, 3) == [(0, 3), (2, 3), (1, 2)]  # right: no right


def test_neighbors_each_corner():
    grid = make_grid(3, 4)
    assert get_neighbors(grid, 0, 3) == [(1, 3), (0, 2)]  # top-right
    assert get_neighbors(grid, 2, 0) == [(1, 0), (2, 1)]  # bottom-left
    assert get_neighbors(grid, 2, 3) == [(1, 3), (2, 2)]  # bottom-right


# ---------- get_neighbors: edge cases the spec is silent on ----------

def test_neighbors_one_by_one_grid_has_none():
    grid = make_grid(1, 1)
    assert get_neighbors(grid, 0, 0) == []


def test_neighbors_do_not_depend_on_site_states():
    # Neighbors are about position only. Depleting sites must not change them.
    grid = make_grid(3, 4)
    grid[0][1] = DEPLETED
    grid[1][1] = DEPLETED
    assert get_neighbors(grid, 1, 1) == [(0, 1), (2, 1), (1, 0), (1, 2)]


def test_neighbors_of_off_grid_site_raises_error():
    grid = make_grid(3, 4)
    with pytest.raises(ValueError):
        get_neighbors(grid, -1, 0)
    with pytest.raises(ValueError):
        get_neighbors(grid, 3, 0)


# ---------- get_neighbors: whole 40 x 40 grid ----------

def test_neighbor_counts_on_full_grid():
    # Expected counts worked out by hand in notes/model_plan_v1.md:
    #   interior 38 * 38 = 1444, edge 4 * 38 = 152, corner 4.
    grid = make_grid(40, 40)
    count_by_size = {2: 0, 3: 0, 4: 0}
    for row in range(40):
        for col in range(40):
            n = len(get_neighbors(grid, row, col))
            count_by_size[n] += 1
    assert count_by_size == {4: 1444, 3: 152, 2: 4}


def test_neighbor_relation_is_symmetric():
    # If B is a neighbor of A, then A must be a neighbor of B.
    grid = make_grid(40, 40)
    for row in range(40):
        for col in range(40):
            for r, c in get_neighbors(grid, row, col):
                assert (row, col) in get_neighbors(grid, r, c)
