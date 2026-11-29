"""Comparison experiment v1: random vs. clustered depletion at Kim's three levels.

Design (agreed Nov 22, 2026):
- Depletion fractions 0.15, 0.31, 0.53: Kim et al. (2001) groups after 1, 2, and
  3 PAN injections (abstract, p. 957; Fig. 4B). [Literature-supported]
- Patterns: random and clustered (see depletion.py). [Modeling assumption]
- Seeds 0-19: 20 replicates per (fraction, pattern), 120 runs in all.
- Random and clustered are compared as GROUPS (mean, SD, min, max), not
  seed-by-seed. The two patterns use the same seed numbers, but a seed does not
  mean "the same glomerulus" across patterns, so pairing by seed would mean nothing.
- Each run is one-shot depletion on a fresh 40 x 40 grid. Predicted sclerosis =
  uncovered sites / all sites (coverage rule in coverage.py). [Modeling assumption]

Run from the project folder with:  python experiment.py
Writes results/comparison_v1_runs.csv and results/comparison_v1_summary.csv.
"""

import csv
import os
import statistics

from coverage import COVERAGE_CUTOFF
from depletion import choose_clustered_sites, choose_random_sites, deplete_sites
from grid import GRID_COLS, GRID_ROWS, make_grid
from timecourse import summarize_grid

FRACTIONS = [0.15, 0.31, 0.53]
PATTERNS = ["random", "clustered"]
SEEDS = list(range(20))  # 0 through 19

RUNS_PATH = os.path.join("results", "comparison_v1_runs.csv")
SUMMARY_PATH = os.path.join("results", "comparison_v1_summary.csv")

RUN_COLUMNS = ["depletion_fraction", "pattern", "seed", "predicted_sclerosis",
               "n_rows", "n_cols", "coverage_cutoff"]
SUMMARY_COLUMNS = ["depletion_fraction", "pattern", "n", "mean", "sd", "min", "max"]

CHOOSERS = {
    "random": choose_random_sites,
    "clustered": choose_clustered_sites,
}


def build_grid(fraction, pattern, seed, n_rows=GRID_ROWS, n_cols=GRID_COLS):
    """Return a fresh grid with round(fraction * sites) sites depleted.

    Uses the given pattern ("random" or "clustered") and seed, so the same
    inputs always give the same grid. Raises ValueError for an unknown pattern.
    """
    if pattern not in CHOOSERS:
        raise ValueError(f"unknown pattern {pattern!r}; use one of {list(CHOOSERS)}")

    grid = make_grid(n_rows, n_cols)
    sites = CHOOSERS[pattern](grid, fraction, seed)
    deplete_sites(grid, sites)
    return grid


def run_one(fraction, pattern, seed, n_rows=GRID_ROWS, n_cols=GRID_COLS):
    """Return predicted sclerosis for one run: uncovered sites / all sites.

    Builds the depleted grid with build_grid, then applies the coverage rule.
    Raises ValueError for an unknown pattern.
    """
    grid = build_grid(fraction, pattern, seed, n_rows, n_cols)
    return summarize_grid(grid)["fraction_uncovered"]


def run_experiment(fractions, patterns, seeds, n_rows=GRID_ROWS, n_cols=GRID_COLS):
    """Run every (fraction, pattern, seed) combination once.

    Returns a list of dicts, one per run, with the keys in RUN_COLUMNS.
    Order: by fraction, then pattern, then seed, as given.
    """
    runs = []
    for fraction in fractions:
        for pattern in patterns:
            for seed in seeds:
                runs.append({
                    "depletion_fraction": fraction,
                    "pattern": pattern,
                    "seed": seed,
                    "predicted_sclerosis": run_one(fraction, pattern, seed,
                                                   n_rows, n_cols),
                    "n_rows": n_rows,
                    "n_cols": n_cols,
                    "coverage_cutoff": COVERAGE_CUTOFF,
                })
    return runs


def summarize_runs(runs):
    """Group runs by (depletion_fraction, pattern) and summarize each group.

    Returns a list of dicts with the keys in SUMMARY_COLUMNS, one per group,
    in the order each group first appears in runs. sd is the sample standard
    deviation (divides by n - 1); with only one run it is undefined, so it
    is reported as nan.
    """
    groups = {}  # dicts keep insertion order, so groups stay in first-seen order
    for run in runs:
        key = (run["depletion_fraction"], run["pattern"])
        groups.setdefault(key, []).append(run["predicted_sclerosis"])

    summary = []
    for (fraction, pattern), values in groups.items():
        summary.append({
            "depletion_fraction": fraction,
            "pattern": pattern,
            "n": len(values),
            "mean": statistics.mean(values),
            "sd": statistics.stdev(values) if len(values) >= 2 else float("nan"),
            "min": min(values),
            "max": max(values),
        })
    return summary


def write_csv(rows, path, columns):
    """Write rows (a list of dicts) to a CSV file at path with the given columns.

    The header row lists the columns in the given order. Creates the folder
    if needed and overwrites any existing file.
    """
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main():
    """Run the full 120-run comparison, save both CSVs, and print the summary."""
    runs = run_experiment(FRACTIONS, PATTERNS, SEEDS)
    summary = summarize_runs(runs)
    write_csv(runs, RUNS_PATH, RUN_COLUMNS)
    write_csv(summary, SUMMARY_PATH, SUMMARY_COLUMNS)

    print(f"{len(runs)} runs saved to {RUNS_PATH}")
    print(f"Summary saved to {SUMMARY_PATH}\n")
    print(f"{'d':>5} {'pattern':>10} {'n':>3} {'mean':>8} {'sd':>8} {'min':>8} {'max':>8}")
    for row in summary:
        print(f"{row['depletion_fraction']:>5} {row['pattern']:>10} {row['n']:>3} "
              f"{row['mean']:>8.4f} {row['sd']:>8.4f} {row['min']:>8.4f} {row['max']:>8.4f}")


if __name__ == "__main__":
    main()
