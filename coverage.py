"""Coverage: is each depleted site covered by its healthy neighbors?

Rule from notes/model_plan_v1.md, section 4 (all Modeling assumptions):
- A depleted site is COVERED if at least half of its in-grid neighbors
  are healthy, and UNCOVERED otherwise.
- In the one-shot model (the long-run end state) and the v1 time course, uncovered
  sites are counted as predicted sclerosis. In the lagged time course
  (timecourse.py), an uncovered site is only "at risk" until it has stayed
  uncovered for `lag` generations; then it is sclerotic.
- The cutoff is our reading of Kim et al. (2001, p. 964, Figs. 7-8):
  surviving podocytes covered at most about 1.6x their normal area.
  Kim does not say which podocytes cover a gap; using neighbors is our choice.

Coverage is not stored in the grid. It is recalculated from the grid
each time, so it always matches the current site states.
"""

from grid import DEPLETED, HEALTHY, get_neighbors, is_in_grid

COVERAGE_CUTOFF = 0.5


def healthy_neighbor_proportion(grid, row, col):
    """Return (healthy in-grid neighbors) / (all in-grid neighbors) for a site.

    Interior sites have 4 neighbors, edge sites 3, corner sites 2.
    Raises ValueError if the site has no neighbors (only on a 1 x 1 grid).
    """
    neighbors = get_neighbors(grid, row, col)
    if len(neighbors) == 0:
        raise ValueError(f"site ({row}, {col}) has no neighbors")

    n_healthy = 0
    for r, c in neighbors:
        if grid[r][c] == HEALTHY:
            n_healthy += 1
    return n_healthy / len(neighbors)


def is_covered(grid, row, col):
    """Return True if depleted site (row, col) is covered, else False.

    Covered means at least half (COVERAGE_CUTOFF) of its in-grid neighbors
    are healthy. A site with no neighbors (1 x 1 grid) is uncovered,
    because no neighbor exists to cover it.
    Raises ValueError if the site is outside the grid or not depleted.
    """
    if not is_in_grid(grid, row, col):
        raise ValueError(f"site ({row}, {col}) is not in the grid")
    if grid[row][col] != DEPLETED:
        raise ValueError(f"site ({row}, {col}) is not depleted")

    if len(get_neighbors(grid, row, col)) == 0:
        return False
    return healthy_neighbor_proportion(grid, row, col) >= COVERAGE_CUTOFF


def classify_depleted_sites(grid):
    """Return (covered, uncovered): two lists of depleted (row, col) sites.

    Sites are listed row by row. Healthy sites are in neither list.
    The grid is not changed.
    """
    covered = []
    uncovered = []
    for row in range(len(grid)):
        for col in range(len(grid[0])):
            if grid[row][col] == DEPLETED:
                if is_covered(grid, row, col):
                    covered.append((row, col))
                else:
                    uncovered.append((row, col))
    return covered, uncovered
