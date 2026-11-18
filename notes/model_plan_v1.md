# Model plan, version 1 (agreed Nov 6, 2026)

Scope: one glomerulus, the **segmental** part of FSGS only. Multiple glomeruli (the
focal part) can come later. No code yet.

Main comparison: **random vs. clustered** depletion at the same total podocyte loss.

Labels: **[Lit]** = Literature-supported (Kim et al. 2001; see `kim2001.md`),
**[Assume]** = Modeling assumption, **[Result]** = Model result.

## 1. What the grid represents

- One site is a patch of filtration surface about the size of **one podocyte's normal
  territory**. So "% podocyte depletion" = fraction of sites that lose their podocyte,
  which matches Kim's x-axis. **[Assume]**
- The grid is a flat 2D square grid (40×40 = 1,600 sites). **[Assume]** Kim also
  measured flat 2D sections (p. 959). **[Lit]**
- **No wraparound.** Neighbors are up, down, left and right, only if inside the grid:
  interior sites have 4, edge sites 3, corner sites 2. **[Assume]**

## 2. Site states

| State | Meaning |
|---|---|
| Healthy | Has its own podocyte |
| Covered | Podocyte lost, but enough healthy neighbors to cover it |
| Uncovered | Podocyte lost, not enough healthy neighbors. **Counted as predicted sclerosis** |

- Podocytes are lost and not replaced (pp. 957, 962–965). **[Lit]**
- Podocyte-free area tracks sclerotic area at the level of rat groups (Fig. 6), and
  scars appear in regions lacking podocyte markers (Fig. 5; p. 962). **[Lit]**
- Every uncovered site counts as sclerosis, and no covered or healthy site does.
  **[Assume]** (Kim's Fig. 6 is group-level; it does not show that every uncovered
  region scars.)

## 3. Inputs

| Input | v1 value | Label |
|---|---|---|
| Grid size | 40×40, no wraparound | [Assume] |
| Depletion fraction `d` | sweep 0–0.6, including 0.15, 0.31, 0.53 | The three values are Kim's levels (abstract, p. 957) [Lit]; the sweep is [Assume] |
| Pattern | `random` or `clustered` | [Assume]; Kim has no spatial-pattern data |
| Coverage cutoff | healthy-neighbor proportion ≥ 0.5 | [Assume]; reasoning based on Kim's 1.6× figure |
| Replicates | 20 per (`d`, pattern) | [Assume] |
| Random seed | fixed, recorded | Reproducibility rule |

**Patterns [Assume]:**
- **Random:** pick `d` × N sites uniformly at random.
- **Clustered:** one connected patch. Pick one random start site, then repeatedly add
  a random in-grid neighbor of the patch until `d` × N sites are depleted.

## 4. Rules (no time loop)

1. **Create depletion:** remove podocytes from the chosen sites, all at once.
   **[Assume]** (ignores how PAN actually acts over time)
2. **Classify each depleted site:**
   `healthy-neighbor proportion = (healthy in-grid neighbors) / (all in-grid neighbors)`.
   If the proportion is **≥ 0.5**, the site is **covered**; otherwise **uncovered**.

   | Site type | Neighbors | Healthy neighbors needed |
   |---|---|---|
   | Interior | 4 | 2 |
   | Edge | 3 | 2 |
   | Corner | 2 | 1 |

That is the whole model. There are no time steps and no sclerosis probability.

**Where the cutoff comes from:**
- **[Lit]:** surviving podocytes covered at most about **1.6×** their normal area
  (Figs. 7–8, p. 964). Kim does not say which neighbors do the covering or how far a
  podocyte can reach.
- **[Assume]:** we read 1.6× as each healthy podocyte having ~0.6 of a site to spare,
  so 2 of 4 neighbors (1.2) can cover a gap. Converting that into "at least half of
  neighbors healthy" is our choice. For corners this lets one healthy neighbor (0.6)
  cover a gap, which goes past the capacity reasoning. We accept that for fairness.

**Known simplifications [Assume]:**
- One healthy site can help several depleted neighbors at once, which can exceed its
  0.6 budget. A v2 could track capacity per podocyte.
- Edge sites (2 of 3 needed) are still somewhat more likely to be uncovered than
  interior sites, because neighbor counts are whole numbers. Corners are roughly
  even with interior sites.
- No further podocyte loss, and no spread of sclerosis to neighbors. Kim discusses
  spread (p. 966) but doesn't test it. Spread would need a time loop, so it waits
  for v2.

## 5. Outputs

- **Primary:** predicted sclerotic fraction = uncovered sites / all 1,600 sites.
  Compare to Kim's proportion of the glomerulus that is sclerotic (Fig. 9).
  **[Result]**
- Also report: covered fraction, and mean ± SD across replicates, for each
  (`d`, pattern).
- **Saved with every run:** all input parameters and the seed.
- Not available in v1: anything over time. v1 predicts the end state, not the state
  on a given day.

## 6. Validation plan

1. `d = 0` gives 0 predicted sclerosis (sanity check).
2. **Main target:** predicted sclerosis increases from d = 0.15 → 0.31 → 0.53 under
   both patterns (Kim shows this trend, Fig. 9 [Lit]; Kim never measured the
   pattern).
3. At d = 0.15 predicted sclerosis should be small (Fig. 7 caption; p. 962). **[Lit]**
4. Does **not** count as validation: sclerosis appearing only where podocytes are
   missing (the rules force it), or the random-vs-clustered difference (that is a
   prediction, a **[Result]**, not checkable against Kim).

**Hand-check for later tests (random pattern).** Chance that a depleted site is
uncovered (fewer than half its neighbors healthy):

| Site type | Count on 40×40 | Chance uncovered |
|---|---|---|
| Interior (4 neighbors) | 1,444 | `4d³(1−d) + d⁴` |
| Edge (3 neighbors) | 152 | `3d²(1−d) + d³` |
| Corner (2 neighbors) | 4 | `d²` |

Expected predicted sclerotic fraction = `d ×` (count-weighted average of the rows):

| d | Interior sites only | Whole 40×40 grid |
|---|---|---|
| 0.15 | 0.0018 | 0.0025 |
| 0.31 | 0.028 | 0.032 |
| 0.53 | 0.190 | 0.199 |

Direction matches Kim, but the curve bends upward while Kim fit a straight line
through only a few points. Report this honestly.

## Decisions made

1. Coverage: a depleted site is covered if **at least half** of its in-grid neighbors
   are healthy. The cutoff is a modeling assumption.
2. ~~No time loop in v1.~~ **Revised Nov 17, 2026:** a simple time course was added
   (see "Revision: time course" below). Uncovered sites = predicted sclerotic area.
3. No wraparound: edge sites have 3 neighbors, corners 2.
4. Clustered = one connected, grown patch. Random vs. clustered is the main
   comparison.

## Rules still arbitrary or not directly supported by Kim et al.

- Site = one podocyte territory; square grid with 4 neighbors (not 8, not hexagonal);
  grid size 40×40 and its edges.
- The 0.5 cutoff, and using a proportion rather than a count.
- Neighbors can help unlimited depleted sites (ignores the 0.6 budget).
- Every uncovered site counts as sclerosis; no covered site does.
- All depletion at once (one-shot) or evenly over generations (time course); no
  further loss past the target; no spread; no lag.
- The two patterns, especially how "clustered" is grown. Any random-vs-clustered
  difference is a model result only.

## Revision: time course (Nov 17, 2026)

Suggested by the TA. Code: `timecourse.py`. Random pattern only for now.

- **Generations are relative simulation steps, not real days.** **[Assume]** Kim
  gives only a rough timeline, and loss after one injection came as a burst,
  completed by day 11 (Discussion), so generations can't be mapped to days.
- **Depletion builds gradually toward the target.** One seed picks every site
  that will be lost, at the start; each generation removes the next slice, about
  the same number each time (default 10 generations). **[Assume]** Loss only
  builds up because podocytes aren't replaced (p. 957). **[Lit]**
- **Coverage is recalculated each generation** from the current grid, using the
  same at-least-half rule. Each generation records the depleted, covered, and
  uncovered (predicted sclerosis) fractions. **[Assume]**
- **No spread or lag rule yet.** Each generation depends only on the current grid,
  so the time course is the one-shot model at increasing depletion, and the last
  generation equals the one-shot result for the same seed. Sclerosis never going
  down is forced by the rules, not evidence. **[Result]**
- **Kim's 15%, 31%, and 53% groups are still validation points, not a time
  series.** They are separate groups of rats, all killed at day 90 (Methods).
  Compare predicted sclerosis at those depletion levels, not the shape of the
  curve over generations. **[Lit]**
