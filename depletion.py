"""Podocyte depletion: choosing which sites lose their podocyte.

Only the RANDOM pattern is here so far (see notes/model_plan_v1.md, section 3).

Modeling assumptions:
- Depletion removes an exact number of podocytes, round(fraction * total sites),
  so every replicate at the same fraction has the same total loss.
- Random depletion: every site is equally likely to be chosen, and no site is
  chosen twice (sampling without replacement).
"""

import random

from grid import DEPLETED, is_in_grid


def all_sites(grid):
    """Return every site in the grid as a (row, col) pair, row by row."""
    sites = []
    for row in range(len(grid)):
        for col in range(len(grid[0])):
            sites.append((row, col))
    return sites


def choose_random_sites(grid, fraction, seed):
    """Return round(fraction * number of sites) different sites, chosen at random.

    fraction must be between 0 and 1. The seed makes the choice reproducible:
    the same grid size, fraction, and seed always give the same sites.
    The grid itself is not changed.
    """
    if fraction < 0 or fraction > 1:
        raise ValueError("fraction must be between 0 and 1")

    sites = all_sites(grid)
    n_to_deplete = round(fraction * len(sites))

    rng = random.Random(seed)  # private generator, not shared with other code
    return rng.sample(sites, n_to_deplete)  # sample = no repeats


def deplete_sites(grid, sites):
    """Set each (row, col) in sites to DEPLETED. Changes the grid in place.

    Raises ValueError if any site is outside the grid. The check happens
    before any change, so a bad list leaves the grid untouched.
    """
    for row, col in sites:
        if not is_in_grid(grid, row, col):
            raise ValueError(f"site ({row}, {col}) is not in the grid")

    for row, col in sites:
        grid[row][col] = DEPLETED
