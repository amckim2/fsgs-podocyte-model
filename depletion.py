"""Podocyte depletion: choosing which sites lose their podocyte.

Two patterns (see notes/model_plan_v1.md, section 3): RANDOM and CLUSTERED.

Modeling assumptions:
- Depletion removes an exact number of podocytes, round(fraction * total sites),
  so every replicate at the same fraction has the same total loss. Both patterns
  use the same count (n_sites_to_deplete), so they can be compared fairly.
- Random depletion: every site is equally likely to be chosen, and no site is
  chosen twice (sampling without replacement).
- Clustered depletion: one connected patch, grown from a random start site by
  repeatedly adding a random healthy site that touches the patch (up, down,
  left, or right). Kim et al. (2001) never measured the spatial pattern of loss.
"""

import random

from grid import DEPLETED, get_neighbors, is_in_grid


def all_sites(grid):
    """Return every site in the grid as a (row, col) pair, row by row."""
    sites = []
    for row in range(len(grid)):
        for col in range(len(grid[0])):
            sites.append((row, col))
    return sites


def n_sites_to_deplete(grid, fraction):
    """Return round(fraction * number of sites): how many sites to deplete.

    Shared by both patterns, so random and clustered always remove the same
    number of sites. fraction must be between 0 and 1.
    """
    if fraction < 0 or fraction > 1:
        raise ValueError("fraction must be between 0 and 1")
    return round(fraction * len(grid) * len(grid[0]))


def choose_random_sites(grid, fraction, seed):
    """Return round(fraction * number of sites) different sites, chosen at random.

    fraction must be between 0 and 1. The seed makes the choice reproducible:
    the same grid size, fraction, and seed always give the same sites.
    The grid itself is not changed.
    """
    n_to_deplete = n_sites_to_deplete(grid, fraction)
    rng = random.Random(seed)  # private generator, not shared with other code
    return rng.sample(all_sites(grid), n_to_deplete)  # sample = no repeats


def choose_clustered_sites(grid, fraction, seed):
    """Return round(fraction * number of sites) sites forming ONE connected patch.

    Growth: pick a random start site. Then, until the patch is big enough, pick
    a random site from the frontier (healthy sites touching the patch), add it,
    and add its new neighbors to the frontier.

    Sites are returned in the order they were added, so the first k sites are
    always a connected patch too. The seed makes the result reproducible.
    The grid itself is not changed.
    """
    n_to_deplete = n_sites_to_deplete(grid, fraction)
    if n_to_deplete == 0:
        return []

    rng = random.Random(seed)  # private generator, not shared with other code
    start = rng.choice(all_sites(grid))

    patch = [start]
    frontier = []      # a list (not a set) so its order, and the result, is fixed
    seen = {start}     # sites already in the patch or the frontier
    add_new_neighbors(grid, start, frontier, seen)

    while len(patch) < n_to_deplete:
        index = rng.randrange(len(frontier))
        site = frontier.pop(index)
        patch.append(site)
        add_new_neighbors(grid, site, frontier, seen)
    return patch


CHOOSERS = {
    "random": choose_random_sites,
    "clustered": choose_clustered_sites,
}


def choose_sites(grid, fraction, pattern, seed):
    """Return the ordered list of sites to deplete for the given pattern.

    pattern is "random" or "clustered"; raises ValueError for anything else.
    Shared by the one-shot experiment and the time course, so both always
    choose sites the same way.
    """
    if pattern not in CHOOSERS:
        raise ValueError(f"unknown pattern {pattern!r}; use one of {list(CHOOSERS)}")
    return CHOOSERS[pattern](grid, fraction, seed)


def add_new_neighbors(grid, site, frontier, seen):
    """Add each neighbor of site that is not yet in seen to frontier and seen.

    Helper for choose_clustered_sites. Changes frontier and seen in place.
    """
    row, col = site
    for neighbor in get_neighbors(grid, row, col):
        if neighbor not in seen:
            frontier.append(neighbor)
            seen.add(neighbor)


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
