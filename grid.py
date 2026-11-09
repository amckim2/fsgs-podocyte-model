"""The glomerulus grid: site states and neighbor lookup.

Modeling assumptions (see notes/model_plan_v1.md):
- The glomerular filtration surface is a flat 2D square grid.
- Each site is one podocyte's normal territory.
- Neighbors are up, down, left, and right only, with no wraparound.

A grid is a list of rows; each row is a list of site states.
grid[row][col] is the state of one site. Row 0 is the top row.
"""

HEALTHY = "healthy"
DEPLETED = "depleted"

GRID_ROWS = 40
GRID_COLS = 40


def make_grid(n_rows=GRID_ROWS, n_cols=GRID_COLS):
    """Return a new grid with n_rows rows and n_cols columns, all HEALTHY.

    Each row is built as its own list, so changing one site never
    changes another.
    """
    if n_rows < 1 or n_cols < 1:
        raise ValueError("grid must have at least 1 row and 1 column")

    grid = []
    for row in range(n_rows):
        new_row = []
        for col in range(n_cols):
            new_row.append(HEALTHY)
        grid.append(new_row)
    return grid


def is_in_grid(grid, row, col):
    """Return True if (row, col) is a site inside the grid, else False."""
    n_rows = len(grid)
    n_cols = len(grid[0])
    return 0 <= row < n_rows and 0 <= col < n_cols


def get_neighbors(grid, row, col):
    """Return the in-grid neighbors of site (row, col) as (row, col) pairs.

    Checks up, down, left, right, in that order, and keeps only the
    ones inside the grid (no wraparound). Interior sites have 4 neighbors,
    edge sites 3, and corner sites 2.
    Raises ValueError if (row, col) itself is not in the grid.
    """
    if not is_in_grid(grid, row, col):
        raise ValueError(f"site ({row}, {col}) is not in the grid")

    candidates = [
        (row - 1, col),  # up
        (row + 1, col),  # down
        (row, col - 1),  # left
        (row, col + 1),  # right
    ]

    neighbors = []
    for r, c in candidates:
        if is_in_grid(grid, r, c):
            neighbors.append((r, c))
    return neighbors
