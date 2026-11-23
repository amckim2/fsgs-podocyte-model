"""Tests for depletion.py. Run from the project folder with:  python -m pytest

Most tests use the same small 3 x 4 grid as test_grid.py (12 sites), so
counts can be checked by hand: e.g. fraction 0.25 -> 0.25 * 12 = 3 sites.
"""

import random

import pytest

from depletion import (
    all_sites,
    choose_clustered_sites,
    choose_random_sites,
    deplete_sites,
    n_sites_to_deplete,
)
from grid import DEPLETED, HEALTHY, make_grid


def count_state(grid, state):
    """Test helper: how many sites in the grid have this state."""
    return sum(row.count(state) for row in grid)


# ---------- all_sites ----------

def test_all_sites_small_grid_exact_list():
    grid = make_grid(2, 3)
    assert all_sites(grid) == [(0, 0), (0, 1), (0, 2),
                               (1, 0), (1, 1), (1, 2)]


def test_all_sites_one_by_one():
    assert all_sites(make_grid(1, 1)) == [(0, 0)]


def test_all_sites_full_grid_has_each_site_once():
    sites = all_sites(make_grid(40, 40))
    assert len(sites) == 1600
    assert len(set(sites)) == 1600     # no duplicates


# ---------- choose_random_sites: exact count ----------

@pytest.mark.parametrize("fraction, expected", [
    (0.0, 0),     # 0 * 12
    (0.25, 3),    # 0.25 * 12
    (0.5, 6),     # 0.5 * 12
    (1.0, 12),    # every site
])
def test_choose_gives_exact_count_small_grid(fraction, expected):
    grid = make_grid(3, 4)
    assert len(choose_random_sites(grid, fraction, seed=1)) == expected


@pytest.mark.parametrize("fraction, expected", [
    (0.15, 240),  # Kim et al. 2001 depletion levels, times 1600 sites
    (0.31, 496),
    (0.53, 848),
])
def test_choose_gives_exact_count_kim_levels(fraction, expected):
    grid = make_grid(40, 40)
    assert len(choose_random_sites(grid, fraction, seed=1)) == expected


def test_choose_rounds_to_nearest_whole_site():
    # 0.2 * 12 = 2.4 -> 2 sites; 0.3 * 12 = 3.6 -> 4 sites.
    grid = make_grid(3, 4)
    assert len(choose_random_sites(grid, 0.2, seed=1)) == 2
    assert len(choose_random_sites(grid, 0.3, seed=1)) == 4


def test_choose_exact_halves_round_to_even():
    # Python's round() sends exact halves to the even number:
    # 0.125 * 12 = 1.5 -> 2, but 0.375 * 12 = 4.5 -> 4. Documented, not a bug.
    grid = make_grid(3, 4)
    assert len(choose_random_sites(grid, 0.125, seed=1)) == 2
    assert len(choose_random_sites(grid, 0.375, seed=1)) == 4


# ---------- choose_random_sites: no repeats, all in grid ----------

def test_choose_never_repeats_a_site():
    grid = make_grid(40, 40)
    for seed in range(20):
        sites = choose_random_sites(grid, 0.53, seed)
        assert len(set(sites)) == len(sites)


def test_choose_fraction_one_gives_every_site():
    grid = make_grid(3, 4)
    sites = choose_random_sites(grid, 1.0, seed=7)
    assert sorted(sites) == all_sites(grid)


def test_choose_only_returns_sites_inside_grid():
    grid = make_grid(3, 4)
    valid = set(all_sites(grid))
    for seed in range(20):
        for site in choose_random_sites(grid, 0.5, seed):
            assert site in valid


def test_choose_does_not_change_grid():
    grid = make_grid(3, 4)
    choose_random_sites(grid, 0.5, seed=1)
    assert count_state(grid, HEALTHY) == 12


# ---------- choose_random_sites: seed ----------

def test_same_seed_gives_same_sites():
    grid = make_grid(40, 40)
    assert choose_random_sites(grid, 0.31, seed=42) == \
        choose_random_sites(grid, 0.31, seed=42)


def test_different_seeds_give_different_sites():
    # Two seeds picking the same 496 of 1600 sites is essentially impossible.
    grid = make_grid(40, 40)
    assert set(choose_random_sites(grid, 0.31, seed=1)) != \
        set(choose_random_sites(grid, 0.31, seed=2))


def test_choose_does_not_disturb_global_random():
    # Our private generator must not use up numbers from Python's shared one.
    random.seed(0)
    expected = random.random()
    random.seed(0)
    choose_random_sites(make_grid(3, 4), 0.5, seed=99)
    assert random.random() == expected


# ---------- choose_random_sites: really random, not "first n" ----------

def test_choose_picks_every_site_about_equally_often():
    # With fraction 0.25, each of the 12 sites should be picked in about 25%
    # of runs. Over 4000 seeds: expected 1000 picks per site, SD about 27.
    # Allow +/- 140 (about 5 SD). Fails if, say, the first 3 sites were
    # always chosen (they would get 4000, the others 0).
    grid = make_grid(3, 4)
    counts = {site: 0 for site in all_sites(grid)}
    for seed in range(4000):
        for site in choose_random_sites(grid, 0.25, seed):
            counts[site] += 1
    for site, n in counts.items():
        assert 860 <= n <= 1140, f"site {site} picked {n} times"


# ---------- choose_random_sites: bad input ----------

def test_choose_rejects_fraction_outside_zero_to_one():
    grid = make_grid(3, 4)
    with pytest.raises(ValueError):
        choose_random_sites(grid, -0.1, seed=1)
    with pytest.raises(ValueError):
        choose_random_sites(grid, 1.1, seed=1)


def test_choose_requires_a_seed():
    # Seed has no default, so a result can never be made without one.
    with pytest.raises(TypeError):
        choose_random_sites(make_grid(3, 4), 0.5)


# ---------- deplete_sites ----------

def test_deplete_sets_exactly_those_sites():
    grid = make_grid(3, 4)
    deplete_sites(grid, [(0, 0), (1, 2), (2, 3)])
    for row in range(3):
        for col in range(4):
            if (row, col) in [(0, 0), (1, 2), (2, 3)]:
                assert grid[row][col] == DEPLETED
            else:
                assert grid[row][col] == HEALTHY


def test_deplete_empty_list_changes_nothing():
    grid = make_grid(3, 4)
    deplete_sites(grid, [])
    assert grid == make_grid(3, 4)


def test_deplete_off_grid_site_raises_and_changes_nothing():
    grid = make_grid(3, 4)
    with pytest.raises(ValueError):
        deplete_sites(grid, [(0, 0), (3, 0)])   # (3, 0) is off the grid
    assert grid == make_grid(3, 4)              # (0, 0) was not changed either


# ---------- choose + deplete together ----------

def test_choose_then_deplete_gives_exact_depleted_count():
    grid = make_grid(40, 40)
    deplete_sites(grid, choose_random_sites(grid, 0.31, seed=3))
    assert count_state(grid, DEPLETED) == 496
    assert count_state(grid, HEALTHY) == 1600 - 496


# ---------- n_sites_to_deplete (shared by both patterns) ----------

@pytest.mark.parametrize("n_rows, n_cols, fraction, expected", [
    (3, 4, 0.0, 0),
    (3, 4, 0.25, 3),
    (3, 4, 0.3, 4),       # 3.6 -> 4
    (3, 4, 1.0, 12),
    (40, 40, 0.15, 240),
    (40, 40, 0.31, 496),
    (40, 40, 0.53, 848),
])
def test_n_sites_to_deplete(n_rows, n_cols, fraction, expected):
    assert n_sites_to_deplete(make_grid(n_rows, n_cols), fraction) == expected


def test_n_sites_to_deplete_rejects_bad_fraction():
    with pytest.raises(ValueError):
        n_sites_to_deplete(make_grid(3, 4), -0.1)
    with pytest.raises(ValueError):
        n_sites_to_deplete(make_grid(3, 4), 1.1)


# ---------- choose_clustered_sites ----------
#
# Connectivity is checked with our own flood fill below, which does NOT use
# get_neighbors or the growth code: two sites touch if they are in the same
# row and 1 column apart, or the same column and 1 row apart.

def touches(a, b):
    """Test helper: True if sites a and b are up/down/left/right neighbors."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1


def is_one_connected_patch(sites):
    """Test helper: True if the sites form exactly one connected piece."""
    sites = list(sites)
    if not sites:
        return True
    reached = {sites[0]}
    to_visit = [sites[0]]
    while to_visit:
        current = to_visit.pop()
        for other in sites:
            if other not in reached and touches(current, other):
                reached.add(other)
                to_visit.append(other)
    return len(reached) == len(sites)


def test_flood_fill_helper_itself():
    # Check the checker on hand-drawn cases first.
    assert is_one_connected_patch([(0, 0), (0, 1), (1, 1)])          # L shape
    assert not is_one_connected_patch([(0, 0), (1, 1)])              # diagonal only
    assert not is_one_connected_patch([(0, 0), (0, 1), (2, 3)])      # two pieces
    assert is_one_connected_patch([(2, 2)])
    assert is_one_connected_patch([])


@pytest.mark.parametrize("fraction, expected", [
    (0.0, 0), (1 / 12, 1), (0.25, 3), (0.5, 6), (1.0, 12),
])
def test_clustered_exact_count_small_grid(fraction, expected):
    sites = choose_clustered_sites(make_grid(3, 4), fraction, seed=1)
    assert len(sites) == expected


@pytest.mark.parametrize("fraction, expected", [
    (0.15, 240), (0.31, 496), (0.53, 848),
])
def test_clustered_exact_count_kim_levels(fraction, expected):
    sites = choose_clustered_sites(make_grid(40, 40), fraction, seed=1)
    assert len(sites) == expected


def test_clustered_and_random_always_same_count():
    grid = make_grid(40, 40)
    for step in range(0, 101):
        fraction = step / 100
        assert len(choose_clustered_sites(grid, fraction, seed=step)) == \
            len(choose_random_sites(grid, fraction, seed=step))


def test_clustered_never_repeats_and_stays_in_grid():
    grid = make_grid(40, 40)
    valid = set(all_sites(grid))
    for seed in range(20):
        sites = choose_clustered_sites(grid, 0.53, seed)
        assert len(set(sites)) == len(sites)
        assert set(sites) <= valid


def test_clustered_is_one_connected_patch_small_grid():
    grid = make_grid(3, 4)
    for seed in range(50):
        for fraction in (0.25, 0.5, 0.75):
            assert is_one_connected_patch(choose_clustered_sites(grid, fraction, seed))


def test_clustered_is_one_connected_patch_kim_levels():
    grid = make_grid(40, 40)
    for seed in range(5):
        for fraction in (0.15, 0.31, 0.53):
            assert is_one_connected_patch(choose_clustered_sites(grid, fraction, seed))


def test_clustered_every_growth_step_is_connected():
    # Sites come back in growth order, so every prefix must also be one patch.
    sites = choose_clustered_sites(make_grid(10, 10), 0.6, seed=3)
    for k in range(1, len(sites) + 1):
        assert is_one_connected_patch(sites[:k])


def test_clustered_two_of_three_in_a_row_must_be_adjacent():
    # Hand check: on a 1 x 3 strip, 2 connected sites can only be the left
    # pair or the right pair, never the two ends.
    grid = make_grid(1, 3)
    seen = set()
    for seed in range(100):
        seen.add(frozenset(choose_clustered_sites(grid, 2 / 3, seed)))
    assert seen == {frozenset({(0, 0), (0, 1)}), frozenset({(0, 1), (0, 2)})}


def test_clustered_two_sites_always_touch():
    grid = make_grid(3, 4)
    for seed in range(100):
        a, b = choose_clustered_sites(grid, 2 / 12, seed)
        assert touches(a, b)


def test_clustered_fraction_one_gives_every_site():
    grid = make_grid(3, 4)
    assert sorted(choose_clustered_sites(grid, 1.0, seed=7)) == all_sites(grid)


def test_clustered_one_by_one_grid():
    assert choose_clustered_sites(make_grid(1, 1), 1.0, seed=1) == [(0, 0)]


def test_clustered_start_site_is_equally_likely_anywhere():
    # The first site returned is the start. Over 1200 seeds on 12 sites,
    # each should be the start about 100 times (SD about 10). Allow 50-150.
    grid = make_grid(3, 4)
    counts = {site: 0 for site in all_sites(grid)}
    for seed in range(1200):
        counts[choose_clustered_sites(grid, 0.25, seed)[0]] += 1
    for site, n in counts.items():
        assert 50 <= n <= 150, f"site {site} was the start {n} times"


def test_clustered_same_seed_same_patch():
    grid = make_grid(40, 40)
    assert choose_clustered_sites(grid, 0.31, seed=42) == \
        choose_clustered_sites(grid, 0.31, seed=42)


def test_clustered_different_seeds_different_patches():
    grid = make_grid(40, 40)
    assert set(choose_clustered_sites(grid, 0.31, seed=1)) != \
        set(choose_clustered_sites(grid, 0.31, seed=2))


def test_clustered_does_not_change_grid():
    grid = make_grid(3, 4)
    choose_clustered_sites(grid, 0.5, seed=1)
    assert count_state(grid, HEALTHY) == 12


def test_clustered_does_not_disturb_global_random():
    random.seed(0)
    expected = random.random()
    random.seed(0)
    choose_clustered_sites(make_grid(3, 4), 0.5, seed=99)
    assert random.random() == expected


def test_clustered_rejects_bad_fraction_and_requires_seed():
    grid = make_grid(3, 4)
    with pytest.raises(ValueError):
        choose_clustered_sites(grid, 1.1, seed=1)
    with pytest.raises(TypeError):
        choose_clustered_sites(grid, 0.5)


def test_clustered_then_deplete_gives_exact_depleted_count():
    grid = make_grid(40, 40)
    deplete_sites(grid, choose_clustered_sites(grid, 0.31, seed=3))
    assert count_state(grid, DEPLETED) == 496
