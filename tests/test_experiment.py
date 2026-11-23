"""Tests for experiment.py. Run from the project folder with:  python -m pytest

Strategy: check run_one on tiny grids whose answer can be worked out by hand,
check the bookkeeping of run_experiment and summarize_runs against hand-computed
numbers, round-trip write_csv through a temporary file, and finally compare the
random-pattern means to the analytic formula in notes/model_plan_v1.md
(section 6), which is computed independently of the simulation.
"""

import csv
import math

import pytest

from experiment import (RUN_COLUMNS, SUMMARY_COLUMNS, run_experiment, run_one,
                        summarize_runs, write_csv)


# ---------- run_one ----------

@pytest.mark.parametrize("pattern", ["random", "clustered"])
def test_run_one_no_depletion_gives_no_sclerosis(pattern):
    assert run_one(0.0, pattern, seed=0) == 0.0


@pytest.mark.parametrize("pattern", ["random", "clustered"])
def test_run_one_full_depletion_gives_full_sclerosis(pattern):
    # Every site depleted -> no healthy neighbors anywhere -> all uncovered.
    assert run_one(1.0, pattern, seed=0) == 1.0


def test_run_one_clustered_on_1x3_is_always_one_third():
    # 1 x 3 grid, deplete 2 sites. A connected patch is {0,1} or {1,2}.
    # The END site of the patch: its only neighbor is depleted -> 0/1 healthy -> uncovered.
    # The MIDDLE site: 1 of 2 neighbors healthy -> 0.5 -> covered.
    # So exactly 1 of 3 sites is uncovered, whatever the seed.
    for seed in range(20):
        assert run_one(2 / 3, "clustered", seed, n_rows=1, n_cols=3) == pytest.approx(1 / 3)


def test_run_one_random_on_1x3_can_split_the_loss():
    # Random can also pick {0,2}: both ends, each with its one neighbor healthy,
    # so both are covered -> 0. Adjacent pairs give 1/3 (see test above).
    results = [run_one(2 / 3, "random", seed, n_rows=1, n_cols=3) for seed in range(20)]
    for r in results:
        assert r == pytest.approx(0) or r == pytest.approx(1 / 3)
    assert 0 in results                                  # the split pair happens
    assert any(r == pytest.approx(1 / 3) for r in results)  # and so do adjacent pairs


def test_run_one_same_inputs_same_answer():
    assert run_one(0.31, "random", 7) == run_one(0.31, "random", 7)
    assert run_one(0.31, "clustered", 7) == run_one(0.31, "clustered", 7)


def test_run_one_different_seeds_can_differ():
    # Guards against a function that ignores the seed.
    values = {run_one(0.53, "random", seed) for seed in range(5)}
    assert len(values) > 1


def test_run_one_unknown_pattern_raises():
    with pytest.raises(ValueError):
        run_one(0.15, "striped", 0)


# ---------- run_experiment ----------

def test_run_experiment_one_row_per_combination_in_order():
    runs = run_experiment([0.15, 0.53], ["random", "clustered"], [0, 1, 2],
                          n_rows=5, n_cols=5)
    assert len(runs) == 2 * 2 * 3
    keys = [(r["depletion_fraction"], r["pattern"], r["seed"]) for r in runs]
    expected = [(f, p, s) for f in [0.15, 0.53]
                for p in ["random", "clustered"] for s in [0, 1, 2]]
    assert keys == expected


def test_run_experiment_values_match_run_one_and_record_parameters():
    runs = run_experiment([0.31], ["random", "clustered"], [3, 4], n_rows=6, n_cols=4)
    for r in runs:
        assert list(r.keys()) == RUN_COLUMNS
        assert r["predicted_sclerosis"] == run_one(r["depletion_fraction"], r["pattern"],
                                                   r["seed"], n_rows=6, n_cols=4)
        assert r["n_rows"] == 6
        assert r["n_cols"] == 4
        assert r["coverage_cutoff"] == 0.5


def test_run_experiment_no_seeds_gives_no_runs():
    assert run_experiment([0.15], ["random"], []) == []


# ---------- summarize_runs ----------

def make_runs(fraction, pattern, values):
    """Test helper: fake run dicts with the given predicted_sclerosis values."""
    return [{"depletion_fraction": fraction, "pattern": pattern, "seed": i,
             "predicted_sclerosis": v} for i, v in enumerate(values)]


def test_summarize_hand_computed_group():
    # Values 2,4,4,4,5,5,7,9: mean 5; squared deviations sum to 32;
    # sample SD = sqrt(32 / 7).
    [row] = summarize_runs(make_runs(0.15, "random", [2, 4, 4, 4, 5, 5, 7, 9]))
    assert list(row.keys()) == SUMMARY_COLUMNS
    assert row["depletion_fraction"] == 0.15
    assert row["pattern"] == "random"
    assert row["n"] == 8
    assert row["mean"] == pytest.approx(5)
    assert row["sd"] == pytest.approx(math.sqrt(32 / 7))
    assert row["min"] == 2
    assert row["max"] == 9


def test_summarize_keeps_patterns_and_fractions_apart_in_first_seen_order():
    runs = (make_runs(0.31, "clustered", [0.1, 0.3])
            + make_runs(0.31, "random", [0.5, 0.7])
            + make_runs(0.15, "random", [0.0, 0.2]))
    summary = summarize_runs(runs)
    assert [(s["depletion_fraction"], s["pattern"]) for s in summary] == [
        (0.31, "clustered"), (0.31, "random"), (0.15, "random")]
    assert [s["mean"] for s in summary] == pytest.approx([0.2, 0.6, 0.1])
    assert [s["n"] for s in summary] == [2, 2, 2]


def test_summarize_interleaved_runs_still_grouped():
    runs = make_runs(0.15, "random", [1]) + make_runs(0.15, "clustered", [9]) \
        + make_runs(0.15, "random", [3])
    summary = summarize_runs(runs)
    assert len(summary) == 2
    assert summary[0]["n"] == 2 and summary[0]["mean"] == pytest.approx(2)


def test_summarize_single_run_sd_is_nan():
    [row] = summarize_runs(make_runs(0.53, "random", [0.2]))
    assert row["n"] == 1
    assert row["mean"] == row["min"] == row["max"] == 0.2
    assert math.isnan(row["sd"])


def test_summarize_identical_values_sd_is_zero():
    [row] = summarize_runs(make_runs(0.15, "clustered", [0.0, 0.0, 0.0]))
    assert row["sd"] == 0


def test_summarize_no_runs_gives_empty_summary():
    assert summarize_runs([]) == []


# ---------- write_csv ----------

def read_csv(path):
    """Test helper: return (header, rows as lists of strings)."""
    with open(path, newline="") as f:
        lines = list(csv.reader(f))
    return lines[0], lines[1:]


def test_write_csv_round_trip(tmp_path):
    path = tmp_path / "out.csv"
    rows = [{"a": 1, "b": "x"}, {"a": 0.25, "b": "y"}]
    write_csv(rows, str(path), ["a", "b"])
    header, body = read_csv(path)
    assert header == ["a", "b"]
    assert body == [["1", "x"], ["0.25", "y"]]


def test_write_csv_uses_given_column_order(tmp_path):
    path = tmp_path / "out.csv"
    write_csv([{"a": 1, "b": 2}], str(path), ["b", "a"])
    assert read_csv(path) == (["b", "a"], [["2", "1"]])


def test_write_csv_creates_missing_folder(tmp_path):
    path = tmp_path / "new_folder" / "out.csv"
    write_csv([{"a": 1}], str(path), ["a"])
    assert path.exists()


def test_write_csv_no_rows_writes_header_only(tmp_path):
    path = tmp_path / "out.csv"
    write_csv([], str(path), ["a", "b"])
    assert read_csv(path) == (["a", "b"], [])


def test_write_csv_overwrites_old_file(tmp_path):
    path = tmp_path / "out.csv"
    write_csv([{"a": 1}, {"a": 2}], str(path), ["a"])
    write_csv([{"a": 3}], str(path), ["a"])
    assert read_csv(path) == (["a"], [["3"]])


# ---------- independent check against the analytic formula ----------

def expected_random_sclerosis(d):
    """Analytic expected predicted sclerosis for random depletion on 40 x 40.

    From notes/model_plan_v1.md, section 6: a depleted site is uncovered if
    fewer than half its neighbors are healthy. Treats each neighbor as depleted
    with chance d independently (a close approximation for 1,600 sites).
    """
    interior = 4 * d**3 * (1 - d) + d**4   # 0 or 1 of 4 neighbors healthy
    edge = 3 * d**2 * (1 - d) + d**3       # 0 or 1 of 3 neighbors healthy
    corner = d**2                          # 0 of 2 neighbors healthy
    return d * (1444 * interior + 152 * edge + 4 * corner) / 1600


@pytest.mark.parametrize("d", [0.15, 0.31, 0.53])
def test_random_mean_matches_analytic_formula(d):
    runs = run_experiment([d], ["random"], list(range(20)))
    [row] = summarize_runs(runs)
    expected = expected_random_sclerosis(d)
    # Allowance: 4 standard errors of the mean, plus 0.001 for the
    # independence approximation in the formula.
    tolerance = 4 * row["sd"] / math.sqrt(row["n"]) + 0.001
    assert abs(row["mean"] - expected) < tolerance
