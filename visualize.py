"""Figures for the model: grid pictures and the random-vs-clustered summary.

Nothing here changes the model. Covered vs. uncovered comes from the existing
rule in coverage.py (classify_depleted_sites), so the pictures always match
the numbers in results/*.csv.

Run from the project folder with:  python visualize.py
Writes:
  results/fig_grids_d0.31_seed0.png      one random and one clustered grid
  results/fig_sclerosis_vs_depletion.png mean +/- SD from the summary CSV
"""

import csv
import os

import matplotlib
matplotlib.use("Agg")  # draw to files only; no window needed
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from coverage import classify_depleted_sites
from experiment import SUMMARY_PATH, build_grid
from grid import GRID_COLS, GRID_ROWS
from timecourse import STATE_AT_RISK, STATE_COVERED, STATE_HEALTHY, STATE_SCLEROTIC

# Number codes for the three display categories.
HEALTHY_CODE = 0
COVERED_CODE = 1
UNCOVERED_CODE = 2

# Three-category view for the ONE-SHOT model (long-run end state), where every
# uncovered site counts as predicted sclerosis. The lagged time course uses the
# four TIME_STATE_* categories below instead.
# Colors and legend labels, in code order (0, 1, 2).
STATE_COLORS = ["#dcdbd6", "#2a78d6", "#eb6834"]  # light gray, blue, orange
STATE_LABELS = ["Healthy (has podocyte)",
                "Depleted, covered by neighbors",
                "Uncovered (predicted sclerosis)"]

# Four states of the lagged time course (timecourse.py), in code order 0-3.
TIME_STATE_ORDER = [STATE_HEALTHY, STATE_COVERED, STATE_AT_RISK, STATE_SCLEROTIC]
TIME_STATE_COLORS = ["#dcdbd6", "#2a78d6", "#eda100", "#a3301a"]
TIME_STATE_LABELS = ["Healthy (has podocyte)",
                     "Depleted, covered by neighbors",
                     "Uncovered, at risk",
                     "Sclerotic (permanent)"]

# Lines in the time-course plot: (record key, label, style).
TIME_COURSE_LINES = [
    ("fraction_depleted", "Depleted",
     {"color": "#52514e", "linestyle": "-", "marker": "o"}),
    ("fraction_at_risk", "At risk (uncovered, not yet sclerotic)",
     {"color": "#eda100", "linestyle": "--", "marker": "^"}),
    ("fraction_sclerotic", "Sclerotic (predicted sclerosis)",
     {"color": "#a3301a", "linestyle": "-", "marker": "s"}),
]

# Line styles for the two depletion patterns in the summary figure.
PATTERN_STYLES = {
    "random": {"color": "#52514e", "linestyle": "-", "marker": "o"},
    "clustered": {"color": "#6250d6", "linestyle": "--", "marker": "s"},
}

EXAMPLE_FRACTION = 0.31  # Kim et al. (2001) middle level (2 injections)
EXAMPLE_SEED = 0
GRIDS_FIG_PATH = os.path.join("results", "fig_grids_d0.31_seed0.png")
SUMMARY_FIG_PATH = os.path.join("results", "fig_sclerosis_vs_depletion.png")


def state_matrix(grid):
    """Return a same-shaped list of lists of codes: 0 healthy, 1 covered, 2 uncovered.

    Covered and uncovered come from classify_depleted_sites (coverage.py).
    Every site in neither list is healthy. The grid is not changed.
    """
    covered, uncovered = classify_depleted_sites(grid)

    codes = []
    for row in range(len(grid)):
        codes.append([HEALTHY_CODE] * len(grid[0]))
    for row, col in covered:
        codes[row][col] = COVERED_CODE
    for row, col in uncovered:
        codes[row][col] = UNCOVERED_CODE
    return codes


def fraction_with_code(codes, code):
    """Return the fraction of sites in a code matrix that equal code."""
    n_sites = len(codes) * len(codes[0])
    n_match = sum(row.count(code) for row in codes)
    return n_match / n_sites


def plot_grid(ax, grid, title):
    """Draw one grid on a matplotlib axes, colored by healthy/covered/uncovered."""
    colormap = ListedColormap(STATE_COLORS)
    ax.imshow(state_matrix(grid), cmap=colormap, vmin=0, vmax=2,
              interpolation="nearest")
    ax.set_title(title, fontsize=11)
    ax.set_xticks([])
    ax.set_yticks([])


def time_state_codes(states):
    """Turn a lagged-time-course state matrix (names) into codes 0-3.

    Order: healthy 0, covered 1, at risk 2, sclerotic 3 (TIME_STATE_ORDER).
    """
    code_of = {state: code for code, state in enumerate(TIME_STATE_ORDER)}
    return [[code_of[state] for state in row] for row in states]


def time_state_figure(states, title):
    """Return a new figure of one 4-state grid snapshot from run_lagged_time_course.

    The caller is responsible for closing the figure (plt.close).
    """
    fig, ax = plt.subplots(figsize=(5.5, 6.4))
    ax.imshow(time_state_codes(states), cmap=ListedColormap(TIME_STATE_COLORS),
              vmin=0, vmax=3, interpolation="nearest")
    ax.set_title(title, fontsize=11)
    ax.set_xticks([])
    ax.set_yticks([])
    handles = [Patch(facecolor=color, label=label)
               for color, label in zip(TIME_STATE_COLORS, TIME_STATE_LABELS)]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0.1, 1, 0.96))  # leave room for title and legend
    return fig


def time_course_figure(records, n_generations, current_generation):
    """Return a line plot of depleted, at-risk, and sclerotic fractions per generation.

    records: the "records" list from run_lagged_time_course.
    Generations after n_generations are the follow-up phase (shaded).
    A vertical line marks current_generation. Caller closes the figure.
    """
    generations = [record["generation"] for record in records]
    fig, ax = plt.subplots(figsize=(8, 3.8))

    last = generations[-1]
    if last > n_generations:
        ax.axvspan(n_generations + 0.5, last + 0.5, color="#e4e3df", zorder=0,
                   label="Follow-up phase: no new podocyte loss")
    ax.axvline(current_generation, color="#0b0b0b", linewidth=1, alpha=0.5,
               label="Selected generation")

    for key, label, style in TIME_COURSE_LINES:
        ax.plot(generations, [record[key] for record in records], label=label,
                linewidth=2, markersize=6, **style)

    ax.set_xlabel("Generation (relative simulation step, not days)")
    ax.set_ylabel("Fraction of all sites")
    ax.set_xlim(-0.5, last + 0.5)
    ax.set_ylim(0, max(0.05, max(r["fraction_depleted"] for r in records) * 1.1))
    ax.grid(alpha=0.3)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    fig.tight_layout()
    return fig


def state_legend_handles():
    """Return legend patches for the three grid categories."""
    return [Patch(facecolor=color, label=label)
            for color, label in zip(STATE_COLORS, STATE_LABELS)]


def plot_pattern_comparison(fraction, seed, path,
                            n_rows=GRID_ROWS, n_cols=GRID_COLS):
    """Save a figure with one random and one clustered grid (same fraction and seed).

    Each panel title gives that grid's predicted sclerosis fraction.
    Returns {"random": fraction_uncovered, "clustered": fraction_uncovered}.
    """
    fig, axes = plt.subplots(1, 2, figsize=(9, 5.2))
    uncovered = {}
    for ax, pattern in zip(axes, ["random", "clustered"]):
        grid = build_grid(fraction, pattern, seed, n_rows, n_cols)
        uncovered[pattern] = fraction_with_code(state_matrix(grid), UNCOVERED_CODE)
        plot_grid(ax, grid, f"{pattern.capitalize()}\n"
                            f"predicted sclerosis = {uncovered[pattern]:.3f}")

    fig.suptitle(f"Same podocyte loss (d = {fraction}), different pattern  "
                 f"[{n_rows}x{n_cols} grid, seed {seed}]", fontsize=12)
    fig.legend(handles=state_legend_handles(), loc="lower center", ncol=3,
               frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0.07, 1, 0.93))  # leave room for suptitle and legend
    save_figure(fig, path)
    return uncovered


def read_summary_csv(path):
    """Read a comparison summary CSV and return a list of dicts with numbers converted.

    depletion_fraction, mean, sd, min, max become floats; n becomes an int;
    pattern stays a string.
    """
    rows = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            rows.append({
                "depletion_fraction": float(row["depletion_fraction"]),
                "pattern": row["pattern"],
                "n": int(row["n"]),
                "mean": float(row["mean"]),
                "sd": float(row["sd"]),
                "min": float(row["min"]),
                "max": float(row["max"]),
            })
    return rows


def rows_for_pattern(summary_rows, pattern):
    """Return the summary rows for one pattern, sorted by depletion fraction."""
    rows = [row for row in summary_rows if row["pattern"] == pattern]
    return sorted(rows, key=lambda row: row["depletion_fraction"])


def plot_sclerosis_vs_depletion(summary_rows, path):
    """Save a line plot of mean +/- SD predicted sclerosis vs. depletion, per pattern."""
    fig, ax = plt.subplots(figsize=(6.5, 4.8))
    for pattern, style in PATTERN_STYLES.items():
        rows = rows_for_pattern(summary_rows, pattern)
        if not rows:
            continue
        x = [row["depletion_fraction"] for row in rows]
        y = [row["mean"] for row in rows]
        sd = [row["sd"] for row in rows]
        n = rows[0]["n"]
        ax.errorbar(x, y, yerr=sd, capsize=4, linewidth=2, markersize=8,
                    label=f"{pattern} (n = {n} per point)", **style)
        ax.annotate(pattern, (x[-1], y[-1]), xytext=(8, 0),
                    textcoords="offset points", va="center", fontsize=10,
                    color="#0b0b0b")

    ax.set_xlabel("Podocyte depletion fraction d\n"
                  "(0.15, 0.31, 0.53 = Kim et al. 2001 groups after 1, 2, 3 injections)")
    ax.set_ylabel("Predicted sclerotic fraction\n(uncovered sites / all sites)")
    ax.set_title("Model result: mean ± SD across seeds, 40x40 grid\n"
                 "(SD bars are often smaller than the markers)", fontsize=11)
    ax.set_xlim(0, 0.65)
    ax.set_ylim(0, 0.6)
    ax.grid(alpha=0.3)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    save_figure(fig, path)


def save_figure(fig, path):
    """Save fig to path as a PNG (creating the folder if needed) and close it."""
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    """Make both figures and print where they were saved."""
    uncovered = plot_pattern_comparison(EXAMPLE_FRACTION, EXAMPLE_SEED, GRIDS_FIG_PATH)
    print(f"Saved {GRIDS_FIG_PATH}  (d = {EXAMPLE_FRACTION}, seed = {EXAMPLE_SEED}, "
          f"random = {uncovered['random']:.4f}, clustered = {uncovered['clustered']:.4f})")

    plot_sclerosis_vs_depletion(read_summary_csv(SUMMARY_PATH), SUMMARY_FIG_PATH)
    print(f"Saved {SUMMARY_FIG_PATH}  (from {SUMMARY_PATH})")


if __name__ == "__main__":
    main()
