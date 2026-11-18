"""Tests for timecourse.py. Run from the project folder with:  python -m pytest

Strategy: check the schedule arithmetic by hand, check one-generation summaries
on a hand-drawn grid, then check the whole time course against the one-shot
model (choose_random_sites + deplete_sites), which is already tested.
"""

import pytest

from depletion import choose_random_sites, deplete_sites
from grid import DEPLETED, HEALTHY, make_grid
from timecourse import depletion_schedule, run_time_course, summarize_grid


def grid_from_picture(lines):
    """Test helper: build a grid from strings, "X" = depleted, "." = healthy."""
    return [[DEPLETED if ch == "X" else HEALTHY for ch in line] for line in lines]


# ---------- depletion_schedule ----------

def test_schedule_kim_level_over_ten_generations():
    # 0.15 * 1600 = 240 sites, 24 per generation.
    assert depletion_schedule(240, 10) == [0, 24, 48, 72, 96, 120,
                                           144, 168, 192, 216, 240]


def test_schedule_uneven_split_rounds():
    # 6 sites over 4 generations: 0, 1.5, 3, 4.5, 6 -> round -> 0, 2, 3, 4, 6.
    # (Python rounds exact halves to the even number.)
    assert depletion_schedule(6, 4) == [0, 2, 3, 4, 6]


def test_schedule_one_generation_is_all_at_once():
    assert depletion_schedule(496, 1) == [0, 496]


def test_schedule_zero_target_stays_zero():
    assert depletion_schedule(0, 10) == [0] * 11


def test_schedule_more_generations_than_sites():
    # 3 sites over 10 generations: some generations lose nothing.
    # 0, 0.3, 0.6, 0.9, 1.2, 1.5, 1.8, 2.1, 2.4, 2.7, 3
    assert depletion_schedule(3, 10) == [0, 0, 1, 1, 1, 2, 2, 2, 2, 3, 3]


def test_schedule_always_starts_at_zero_ends_at_target_never_decreases():
    for n_target in range(0, 60):
        for n_generations in range(1, 15):
            s = depletion_schedule(n_target, n_generations)
            assert len(s) == n_generations + 1
            assert s[0] == 0
            assert s[-1] == n_target
            for a, b in zip(s, s[1:]):
                assert a <= b


def test_schedule_rejects_zero_generations():
    with pytest.raises(ValueError):
        depletion_schedule(240, 0)


# ---------- summarize_grid ----------

def test_summarize_mixed_grid_worked_by_hand():
    # Same grid as test_coverage.py: 6 depleted, 4 covered, 2 uncovered, of 12.
    grid = grid_from_picture(["XX..",
                              "X.X.",
                              "..XX"])
    assert summarize_grid(grid) == {
        "fraction_depleted": 6 / 12,
        "fraction_covered": 4 / 12,
        "fraction_uncovered": 2 / 12,
    }


def test_summarize_healthy_grid_is_all_zero():
    assert summarize_grid(make_grid(3, 4)) == {
        "fraction_depleted": 0.0,
        "fraction_covered": 0.0,
        "fraction_uncovered": 0.0,
    }


def test_summarize_all_depleted():
    grid = grid_from_picture(["XXXX", "XXXX", "XXXX"])
    assert summarize_grid(grid) == {
        "fraction_depleted": 1.0,
        "fraction_covered": 0.0,
        "fraction_uncovered": 1.0,
    }


# ---------- run_time_course: shape and parameters ----------

def test_time_course_has_one_record_per_generation_including_zero():
    result = run_time_course(0.15, seed=1)
    generations = [r["generation"] for r in result["records"]]
    assert generations == list(range(11))      # default: 10 generations


def test_time_course_records_its_parameters():
    result = run_time_course(0.31, seed=7, n_generations=5, n_rows=3, n_cols=4)
    assert result["parameters"] == {
        "target_fraction": 0.31, "seed": 7, "n_generations": 5,
        "n_rows": 3, "n_cols": 4, "pattern": "random",
    }


def test_generation_zero_is_all_healthy():
    first = run_time_course(0.53, seed=1)["records"][0]
    assert first == {"generation": 0, "fraction_depleted": 0.0,
                     "fraction_covered": 0.0, "fraction_uncovered": 0.0}


# ---------- run_time_course: depletion follows the schedule ----------

def test_depleted_fraction_follows_schedule_kim_level():
    # 240 sites over 10 generations = 24 more each generation, out of 1600.
    records = run_time_course(0.15, seed=1)["records"]
    for g, record in enumerate(records):
        assert record["fraction_depleted"] == (24 * g) / 1600


def test_depleted_fraction_follows_schedule_small_grid():
    # 3 x 4 grid, target 0.5 -> 6 sites; over 4 generations: 0, 2, 3, 4, 6.
    records = run_time_course(0.5, seed=3, n_generations=4,
                              n_rows=3, n_cols=4)["records"]
    counts = [round(r["fraction_depleted"] * 12) for r in records]
    assert counts == [0, 2, 3, 4, 6]


def test_target_zero_stays_healthy_every_generation():
    for record in run_time_course(0.0, seed=1)["records"]:
        assert record["fraction_depleted"] == 0.0
        assert record["fraction_uncovered"] == 0.0


# ---------- run_time_course: agrees with the one-shot model ----------

def one_shot_summary(target_fraction, seed, n_rows=40, n_cols=40, n_sites=None):
    """Test helper: the already-tested one-shot model, summarized.

    If n_sites is given, only the first n_sites of the seed's list are depleted.
    """
    grid = make_grid(n_rows, n_cols)
    sites = choose_random_sites(grid, target_fraction, seed)
    if n_sites is not None:
        sites = sites[:n_sites]
    deplete_sites(grid, sites)
    return summarize_grid(grid)


@pytest.mark.parametrize("target", [0.15, 0.31, 0.53])
def test_last_generation_equals_one_shot_model(target):
    last = run_time_course(target, seed=42)["records"][-1]
    expected = one_shot_summary(target, seed=42)
    assert last == {"generation": 10, **expected}


def test_one_generation_equals_one_shot_model():
    records = run_time_course(0.31, seed=5, n_generations=1)["records"]
    assert len(records) == 2
    assert records[1] == {"generation": 1, **one_shot_summary(0.31, seed=5)}


def test_every_generation_matches_rebuilding_from_scratch():
    # Build each generation's grid fresh from the first n sites of the
    # seed's list and compare. Catches losing sites, double-counting, or
    # depleting the wrong slice.
    records = run_time_course(0.53, seed=9)["records"]
    schedule = depletion_schedule(848, 10)
    for g, record in enumerate(records):
        expected = one_shot_summary(0.53, seed=9, n_sites=schedule[g])
        assert record == {"generation": g, **expected}


# ---------- run_time_course: properties that must hold ----------

def test_covered_plus_uncovered_equals_depleted_every_generation():
    for record in run_time_course(0.53, seed=2)["records"]:
        assert record["fraction_covered"] + record["fraction_uncovered"] == \
            pytest.approx(record["fraction_depleted"])


def test_depleted_and_uncovered_never_decrease():
    # Depletion only builds up, and a depleted site's healthy neighbors can only
    # be lost, so uncovered can't go down. Forced by the rules, not evidence.
    for seed in range(10):
        records = run_time_course(0.53, seed=seed)["records"]
        for before, after in zip(records, records[1:]):
            assert after["fraction_depleted"] > before["fraction_depleted"]
            assert after["fraction_uncovered"] >= before["fraction_uncovered"]


def test_same_seed_gives_same_time_course():
    assert run_time_course(0.31, seed=4) == run_time_course(0.31, seed=4)


def test_different_seeds_give_different_time_courses():
    assert run_time_course(0.31, seed=4)["records"] != \
        run_time_course(0.31, seed=5)["records"]


def test_bad_inputs_raise():
    with pytest.raises(ValueError):
        run_time_course(1.5, seed=1)                 # fraction above 1
    with pytest.raises(ValueError):
        run_time_course(0.31, seed=1, n_generations=0)
