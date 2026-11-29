"""Tests for visualize.py and experiment.build_grid. Run with:  python -m pytest

Strategy: check state_matrix on tiny grids whose coverage can be worked out by
hand, check it agrees with summarize_grid on a full-size grid, round-trip the
summary CSV reader through write_csv, and smoke-test that each figure function
writes a PNG file. Whether a figure LOOKS right is checked by eye, not here.
"""

import pytest

from experiment import SUMMARY_COLUMNS, build_grid, run_one, write_csv
from grid import DEPLETED, HEALTHY, make_grid
from timecourse import summarize_grid
from visualize import (COVERED_CODE, HEALTHY_CODE, UNCOVERED_CODE,
                       fraction_with_code, plot_pattern_comparison,
                       plot_sclerosis_vs_depletion, read_summary_csv,
                       rows_for_pattern, state_matrix)

H, C, U = HEALTHY_CODE, COVERED_CODE, UNCOVERED_CODE


# ---------- state_matrix ----------

def test_state_matrix_all_healthy_is_all_zero():
    assert state_matrix(make_grid(3, 4)) == [[H] * 4 for _ in range(3)]


def test_state_matrix_lone_interior_loss_is_covered():
    # Center of 3 x 3 has 4 healthy neighbors -> 4/4 >= 0.5 -> covered.
    grid = make_grid(3, 3)
    grid[1][1] = DEPLETED
    assert state_matrix(grid) == [[H, H, H],
                                  [H, C, H],
                                  [H, H, H]]


def test_state_matrix_1x3_end_uncovered_middle_covered():
    # [D, D, H]: site 0's only neighbor is depleted -> 0/1 -> uncovered.
    # Site 1 has 1 of 2 neighbors healthy -> 0.5 -> covered (cutoff is >=).
    grid = [[DEPLETED, DEPLETED, HEALTHY]]
    assert state_matrix(grid) == [[U, C, H]]


def test_state_matrix_2x2_three_lost():
    # Every site of a 2 x 2 grid is a corner with 2 neighbors.
    # (0,0): neighbors (0,1), (1,0) both depleted -> 0/2 -> uncovered.
    # (0,1) and (1,0): one neighbor is the healthy (1,1) -> 1/2 -> covered.
    grid = [[DEPLETED, DEPLETED],
            [DEPLETED, HEALTHY]]
    assert state_matrix(grid) == [[U, C],
                                  [C, H]]


def test_state_matrix_does_not_change_grid():
    grid = [[DEPLETED, DEPLETED, HEALTHY]]
    state_matrix(grid)
    assert grid == [[DEPLETED, DEPLETED, HEALTHY]]


@pytest.mark.parametrize("pattern", ["random", "clustered"])
def test_state_matrix_matches_summarize_grid_on_full_grid(pattern):
    # Two independent routes to the same three fractions must agree.
    grid = build_grid(0.31, pattern, seed=0)
    codes = state_matrix(grid)
    summary = summarize_grid(grid)
    assert fraction_with_code(codes, C) == summary["fraction_covered"]
    assert fraction_with_code(codes, U) == summary["fraction_uncovered"]
    assert fraction_with_code(codes, H) == 1 - summary["fraction_depleted"]


# ---------- fraction_with_code ----------

def test_fraction_with_code_hand_example():
    codes = [[H, C], [U, U]]
    assert fraction_with_code(codes, H) == 0.25
    assert fraction_with_code(codes, C) == 0.25
    assert fraction_with_code(codes, U) == 0.5


# ---------- build_grid (experiment.py) ----------

@pytest.mark.parametrize("pattern", ["random", "clustered"])
def test_build_grid_depletes_exact_count(pattern):
    grid = build_grid(0.31, pattern, seed=3)
    n_depleted = sum(row.count(DEPLETED) for row in grid)
    assert n_depleted == round(0.31 * 1600)  # 496


@pytest.mark.parametrize("pattern", ["random", "clustered"])
def test_build_grid_same_seed_same_grid(pattern):
    assert build_grid(0.2, pattern, seed=7) == build_grid(0.2, pattern, seed=7)


def test_build_grid_unknown_pattern_raises():
    with pytest.raises(ValueError):
        build_grid(0.2, "striped", seed=0)


# ---------- read_summary_csv and rows_for_pattern ----------

def test_read_summary_csv_round_trip_converts_types(tmp_path):
    path = tmp_path / "summary.csv"
    rows = [{"depletion_fraction": 0.31, "pattern": "random", "n": 20,
             "mean": 0.034, "sd": 0.005, "min": 0.023, "max": 0.042}]
    write_csv(rows, path, SUMMARY_COLUMNS)
    assert read_summary_csv(path) == rows


def test_read_summary_csv_real_file_has_six_groups():
    rows = read_summary_csv("results/comparison_v1_summary.csv")
    assert len(rows) == 6
    assert {row["pattern"] for row in rows} == {"random", "clustered"}
    assert all(row["n"] == 20 for row in rows)


def test_rows_for_pattern_filters_and_sorts():
    rows = [{"pattern": "random", "depletion_fraction": 0.53},
            {"pattern": "clustered", "depletion_fraction": 0.15},
            {"pattern": "random", "depletion_fraction": 0.15}]
    result = rows_for_pattern(rows, "random")
    assert [row["depletion_fraction"] for row in result] == [0.15, 0.53]


def test_rows_for_pattern_missing_pattern_is_empty():
    assert rows_for_pattern([{"pattern": "random", "depletion_fraction": 0.1}],
                            "clustered") == []


# ---------- figure functions (smoke tests) ----------

def test_plot_pattern_comparison_writes_png_and_matches_run_one(tmp_path):
    path = tmp_path / "grids.png"
    uncovered = plot_pattern_comparison(0.31, 0, str(path))
    assert path.exists() and path.stat().st_size > 0
    for pattern in ["random", "clustered"]:
        assert uncovered[pattern] == run_one(0.31, pattern, 0)


def test_plot_sclerosis_vs_depletion_writes_png(tmp_path):
    path = tmp_path / "summary.png"
    rows = read_summary_csv("results/comparison_v1_summary.csv")
    plot_sclerosis_vs_depletion(rows, str(path))
    assert path.exists() and path.stat().st_size > 0


# ---------- four-state time-course drawing ----------

def test_time_state_codes_hand_example():
    from timecourse import (STATE_AT_RISK, STATE_COVERED, STATE_HEALTHY,
                            STATE_SCLEROTIC)
    from visualize import time_state_codes
    states = [[STATE_HEALTHY, STATE_COVERED],
              [STATE_AT_RISK, STATE_SCLEROTIC]]
    assert time_state_codes(states) == [[0, 1], [2, 3]]


def test_time_state_codes_unknown_state_raises():
    from visualize import time_state_codes
    with pytest.raises(KeyError):
        time_state_codes([["depleted"]])


def test_time_state_figure_one_panel_with_four_legend_entries():
    import matplotlib.pyplot as plt
    from timecourse import run_lagged_time_course
    from visualize import time_state_figure
    states = run_lagged_time_course(0.31, 0, pattern="clustered")["states"][5]
    fig = time_state_figure(states, "title")
    assert len(fig.axes) == 1
    assert fig.axes[0].get_title() == "title"
    assert [t.get_text() for t in fig.legends[0].get_texts()] == [
        "Healthy (has podocyte)", "Depleted, covered by neighbors",
        "Uncovered, at risk", "Sclerotic (permanent)"]
    plt.close(fig)


def test_time_course_figure_plots_the_record_values():
    import matplotlib.pyplot as plt
    from timecourse import run_lagged_time_course
    from visualize import time_course_figure
    records = run_lagged_time_course(0.53, 1, pattern="random", lag=3)["records"]
    fig = time_course_figure(records, n_generations=10, current_generation=4)
    lines = [line for line in fig.axes[0].get_lines() if len(line.get_xdata()) > 2]
    assert len(lines) == 3   # depleted, at risk, sclerotic
    for line, key in zip(lines, ["fraction_depleted", "fraction_at_risk",
                                 "fraction_sclerotic"]):
        assert list(line.get_xdata()) == list(range(13))   # 0-10 + 2 follow-ups
        assert list(line.get_ydata()) == [r[key] for r in records]
    plt.close(fig)
