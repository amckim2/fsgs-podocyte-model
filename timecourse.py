"""Time course: random depletion that builds up over generations.

A generation is a RELATIVE simulation step, not a number of days.

Modeling assumptions:
- One seed chooses all sites that will ever be lost (the target), at the start.
  Each generation removes the next slice of that list, so no site is lost twice
  and the last generation matches the one-shot model with the same seed.
- Loss is spread evenly: about the same number of sites each generation.
- No lag and no spread of sclerosis: each generation, coverage is recalculated
  from the current grid only (rule in coverage.py).

Literature-supported: lost podocytes are not replaced (Kim et al. 2001, p. 957),
so depletion only builds up.
"""

from coverage import classify_depleted_sites
from depletion import choose_random_sites, deplete_sites
from grid import DEPLETED, GRID_COLS, GRID_ROWS, make_grid


def depletion_schedule(n_target, n_generations):
    """Return the running total of depleted sites after each generation.

    The list has n_generations + 1 entries, for generations 0 to n_generations.
    Entry g is round(g / n_generations * n_target), so it starts at 0 and
    ends at exactly n_target. Example: (240, 10) -> [0, 24, 48, ..., 240].
    """
    if n_generations < 1:
        raise ValueError("n_generations must be at least 1")

    schedule = []
    for generation in range(n_generations + 1):
        schedule.append(round(generation * n_target / n_generations))
    return schedule


def summarize_grid(grid):
    """Return the depleted, covered, and uncovered fractions of a grid.

    Each fraction is out of ALL sites, so covered + uncovered = depleted.
    Uncovered is the model's predicted sclerosis.
    """
    n_sites = len(grid) * len(grid[0])
    n_depleted = sum(row.count(DEPLETED) for row in grid)
    covered, uncovered = classify_depleted_sites(grid)
    return {
        "fraction_depleted": n_depleted / n_sites,
        "fraction_covered": len(covered) / n_sites,
        "fraction_uncovered": len(uncovered) / n_sites,
    }


def run_time_course(target_fraction, seed, n_generations=10,
                    n_rows=GRID_ROWS, n_cols=GRID_COLS):
    """Deplete sites gradually up to target_fraction and record each generation.

    Returns a dict with:
      "parameters": every input, so the result can be reproduced;
      "records": one dict per generation (0 to n_generations), each with
                 generation, fraction_depleted, fraction_covered,
                 fraction_uncovered. Generation 0 is the all-healthy grid.
    """
    grid = make_grid(n_rows, n_cols)
    target_sites = choose_random_sites(grid, target_fraction, seed)
    schedule = depletion_schedule(len(target_sites), n_generations)

    records = []
    n_done = 0
    for generation in range(n_generations + 1):
        n_now = schedule[generation]
        deplete_sites(grid, target_sites[n_done:n_now])  # only the new losses
        n_done = n_now

        record = {"generation": generation}
        record.update(summarize_grid(grid))
        records.append(record)

    parameters = {
        "target_fraction": target_fraction,
        "seed": seed,
        "n_generations": n_generations,
        "n_rows": n_rows,
        "n_cols": n_cols,
        "pattern": "random",
    }
    return {"parameters": parameters, "records": records}
