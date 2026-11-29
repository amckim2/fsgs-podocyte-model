"""Time course: depletion that builds up over generations.

A generation is a RELATIVE simulation step, not a number of days.

Two versions live here:
- run_time_course (v1, Nov 17): random only, no lag. Uncovered = sclerosis.
  Kept unchanged as the reference that the lagged version must reproduce
  when lag = 1.
- run_lagged_time_course (v2, Nov 28): random or clustered, with a sclerosis
  lag. Four states: healthy, covered, at risk, sclerotic.

Literature-supported (Kim et al. 2001): lost podocytes are not replaced
(p. 957), so depletion only builds up; podocyte loss came before sclerosis
after one injection (loss by day 11, sclerosis by day 45, p. 962).

Modeling assumptions (both versions):
- One seed chooses all sites that will ever be lost (the target), at the start.
  Each generation removes the next slice of that list, so no site is lost twice.
- Loss is spread evenly: about the same number of sites each generation.
- No spread of sclerosis: coverage is recalculated from the current grid only
  (rule in coverage.py), and a sclerotic site affects its neighbors exactly
  like any other depleted site (it is not healthy).

Modeling assumptions (lagged version only):
- Clustered loss: the target is the ordered connected patch from
  choose_clustered_sites, revealed in order, so the lost area grows outward
  from one start site. Progressive injury has biological precedent (Kim et al.
  2001 found more loss with repeated injections), but outward growth of ONE
  connected patch is our assumption; Kim et al. never measured the spatial
  pattern of loss.
- Sclerosis lag: a depleted site becomes sclerotic only after it has been
  uncovered for `lag` consecutive generations (default 2). The value 2 is our
  choice: Kim et al. show loss before sclerosis, but generations are not days,
  so no lag length can be read from the paper.
- Once sclerotic, always sclerotic.
- After depletion reaches the target, lag - 1 follow-up generations run with NO
  further podocyte loss, so sites first uncovered in the last depletion
  generation have time to become sclerotic. The final generation then has the
  same sclerotic sites as the one-shot model's uncovered sites.
"""

from coverage import classify_depleted_sites
from depletion import choose_random_sites, choose_sites, deplete_sites
from grid import DEPLETED, GRID_COLS, GRID_ROWS, HEALTHY, make_grid

# Site states in the lagged time course.
STATE_HEALTHY = "healthy"      # has its podocyte
STATE_COVERED = "covered"      # depleted, at least half of neighbors healthy
STATE_AT_RISK = "at_risk"      # depleted, uncovered, not yet sclerotic
STATE_SCLEROTIC = "sclerotic"  # uncovered for `lag` generations in a row; permanent

DEFAULT_LAG = 2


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
    In the one-shot model (long-run end state) and the v1 time course, uncovered
    is the predicted sclerosis. The lagged time course uses summarize_states.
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


# ---------- v2: lagged time course (random or clustered) ----------

def update_sclerosis(streaks, sclerotic, covered, uncovered, lag):
    """Apply one generation of the sclerosis-lag rule. Changes streaks and sclerotic in place.

    streaks[row][col] counts consecutive generations each site has been uncovered.
    sclerotic is the set of (row, col) sites that are already sclerotic.
    covered and uncovered are this generation's lists from classify_depleted_sites.

    For each depleted site that is not yet sclerotic:
      uncovered -> streak + 1, and if the streak reaches lag it becomes sclerotic;
      covered   -> streak back to 0.
    Sclerotic sites are skipped: they stay sclerotic and their streak is frozen.
    Returns the list of sites that became sclerotic this generation.
    """
    newly_sclerotic = []
    for row, col in uncovered:
        if (row, col) in sclerotic:
            continue
        streaks[row][col] += 1
        if streaks[row][col] >= lag:
            sclerotic.add((row, col))
            newly_sclerotic.append((row, col))
    for row, col in covered:
        if (row, col) not in sclerotic:
            streaks[row][col] = 0
    return newly_sclerotic


def site_states(grid, sclerotic):
    """Return a same-shaped matrix of state names for the lagged time course.

    healthy   = site still has its podocyte;
    sclerotic = site is in the sclerotic set;
    covered / at_risk = other depleted sites, by the coverage rule.
    The grid is not changed.
    """
    covered, uncovered = classify_depleted_sites(grid)
    states = [[STATE_HEALTHY] * len(grid[0]) for _ in range(len(grid))]
    for row, col in covered:
        states[row][col] = STATE_COVERED
    for row, col in uncovered:
        states[row][col] = STATE_AT_RISK
    for row, col in sclerotic:
        states[row][col] = STATE_SCLEROTIC
    return states


def summarize_states(states):
    """Return the fraction of all sites in each state, plus depleted and uncovered.

    fraction_uncovered = at_risk + sclerotic (every uncovered site, scarred yet
                         or not; kept so results can be compared with v1),
    fraction_depleted  = covered + at_risk + sclerotic.
    Predicted sclerosis in the lagged model is fraction_sclerotic only.
    """
    n_sites = len(states) * len(states[0])
    counts = {STATE_HEALTHY: 0, STATE_COVERED: 0, STATE_AT_RISK: 0, STATE_SCLEROTIC: 0}
    for row in states:
        for state in row:
            counts[state] += 1
    return {
        "fraction_depleted": (n_sites - counts[STATE_HEALTHY]) / n_sites,
        "fraction_covered": counts[STATE_COVERED] / n_sites,
        "fraction_at_risk": counts[STATE_AT_RISK] / n_sites,
        "fraction_sclerotic": counts[STATE_SCLEROTIC] / n_sites,
        "fraction_uncovered": (counts[STATE_AT_RISK] + counts[STATE_SCLEROTIC]) / n_sites,
    }


def run_lagged_time_course(target_fraction, seed, pattern="random", n_generations=10,
                           lag=DEFAULT_LAG, n_rows=GRID_ROWS, n_cols=GRID_COLS):
    """Run the lagged time course and record every generation.

    Generations 0 to n_generations are the "depletion" phase (generation 0 is
    the all-healthy grid). Then lag - 1 "follow-up" generations run with no new
    podocyte loss. Each generation: deplete the next slice of the target list,
    classify coverage, then apply update_sclerosis.

    Returns a dict with:
      "parameters": every input, so the result can be reproduced;
      "records": one dict per generation with generation, phase, and the
                 fractions from summarize_states;
      "states": one state-name matrix per generation (for drawing the grid).
    """
    if not isinstance(lag, int) or lag < 1:
        raise ValueError("lag must be a whole number of at least 1")

    grid = make_grid(n_rows, n_cols)
    target_sites = choose_sites(grid, target_fraction, pattern, seed)
    schedule = depletion_schedule(len(target_sites), n_generations)
    n_follow_up = lag - 1
    schedule = schedule + [schedule[-1]] * n_follow_up  # follow-up: no new loss

    streaks = [[0] * n_cols for _ in range(n_rows)]
    sclerotic = set()
    records = []
    all_states = []
    n_done = 0
    for generation, n_now in enumerate(schedule):
        deplete_sites(grid, target_sites[n_done:n_now])  # only the new losses
        n_done = n_now

        covered, uncovered = classify_depleted_sites(grid)
        update_sclerosis(streaks, sclerotic, covered, uncovered, lag)

        states = site_states(grid, sclerotic)
        record = {"generation": generation,
                  "phase": "depletion" if generation <= n_generations else "follow-up"}
        record.update(summarize_states(states))
        records.append(record)
        all_states.append(states)

    parameters = {
        "target_fraction": target_fraction,
        "seed": seed,
        "pattern": pattern,
        "n_generations": n_generations,
        "lag": lag,
        "n_follow_up": n_follow_up,
        "n_rows": n_rows,
        "n_cols": n_cols,
    }
    return {"parameters": parameters, "records": records, "states": all_states}
