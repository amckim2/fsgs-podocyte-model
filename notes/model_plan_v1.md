# Model plan, version 1 (agreed Nov 6, 2026)

Scope: one glomerulus, the **segmental** part of FSGS only. Multiple glomeruli (the
focal part) can come later. No code yet.

Labels: **[Lit]** = Literature-supported (Kim et al. 2001; see `kim2001.md`),
**[Assume]** = Modeling assumption, **[Result]** = Model result.

## 1. What the grid represents

- One site is a patch of filtration surface about the size of **one podocyte's normal
  territory**. So "% podocyte depletion" = fraction of sites that lose their podocyte,
  which matches Kim's x-axis. **[Assume]**
- The grid is a flat 2D square grid (e.g. 40×40 = 1,600 sites). **[Assume]** Kim also
  measured flat 2D sections (p. 959). **[Lit]**
- The edges wrap around (torus), so every site has exactly 4 neighbors (up, down, left,
  right). The real capillary surface has no edges. **[Assume]**

## 2. States

| State | Meaning |
|---|---|
| Healthy | Covered by its own podocyte |
| Depleted | Podocyte lost. Either **compensated** (covered by neighbors) or **uncovered** |
| Sclerosed | Scarred. Permanent, and gives no coverage to neighbors |

- Podocytes are lost and not replaced; podocyte-free area tracks sclerotic area
  (pp. 957, 962–965). **[Lit]**
- Exactly three states, and sclerosis never reverses. **[Assume]** (The paper shows no
  recovery but doesn't test it.)

## 3. Inputs

| Input | v1 value | Label |
|---|---|---|
| Grid size | 40×40 | [Assume] |
| Depletion fraction `d` | sweep 0–0.6, including 0.15, 0.31, 0.53 | Those three are Kim's levels (abstract, p. 957) [Lit]; the sweep is [Assume] |
| Pattern | `random` or `clustered` | [Assume]; Kim has no spatial-pattern data |
| Min healthy neighbors `k` | 2 | [Assume], derived from Kim's 1.6× figure |
| Sclerosis probability per step `p` | 0.1 | [Assume] |
| Steps `T` | 50 | [Assume] |
| Replicates | 20 | [Assume] |
| Random seed | fixed, recorded | Reproducibility rule |

**Patterns [Assume]:**
- **Random:** pick `d` × N sites uniformly at random.
- **Clustered:** pick one random start site, then grow one patch by repeatedly adding a
  random neighbor of the patch until `d` × N sites are depleted.

## 4. Update rules

**Step 0:** remove podocytes from the chosen sites, all at once. **[Assume]** (ignores
how PAN actually acts over time)

**Compensation rule:** a depleted site is **compensated** if at least `k = 2` of its 4
neighbors are healthy; otherwise it is **uncovered**.
- Surviving podocytes covered at most about **1.6×** their normal area (Figs. 7–8,
  p. 964). **[Lit]**
- So each healthy podocyte has ~0.6 of a site to spare; 2 neighbors × 0.6 = 1.2 ≥ 1
  site, but 1 neighbor (0.6) is not enough. **[Assume]**
- Known simplification: one healthy site can be counted as helping several depleted
  neighbors at once, which can exceed its 0.6 budget. A v2 could track capacity per
  podocyte. **[Assume]**

**Each step 1…T:** every **uncovered** depleted site becomes sclerosed with
probability `p`. **[Assume]**

Not in v1: further podocyte loss, and spread of sclerosis to healthy neighbors (Kim
discusses spread on p. 966 but doesn't test it). **[Assume]**

Consequence to remember: healthy sites never change in v1, so which sites are uncovered
is fixed after step 0. Time only controls *how fast* uncovered sites scar, not *how
many* eventually do. We keep the time loop anyway so v2 can add spread.

## 5. Outputs

- **Primary:** fraction of all sites sclerosed at the end. Compare to Kim's proportion
  of glomerulus that is sclerotic (Fig. 9). **[Result]**
- **Secondary:** sclerosed fraction over time, mean ± SD across replicates. **[Result]**
- **Saved with every run:** all input parameters and the seed.

## 6. Validation plan

1. `d = 0` gives 0 sclerosis (sanity check).
2. **Main target:** sclerosis increases from d = 0.15 → 0.31 → 0.53, under both
   patterns (Kim shows this trend, Fig. 9 [Lit]; Kim never measured the pattern).
3. At d = 0.15 sclerosis should be small (Fig. 7 caption; p. 962). **[Lit]**
4. Does **not** count as validation: sclerosis appearing only where podocytes are
   missing (the rules force it), or the random-vs-clustered difference (that is a
   prediction, a **[Result]**, not checkable against Kim).

**Hand-check for later tests (random pattern):** a depleted site is uncovered when
≥3 of its 4 neighbors are depleted, so final sclerosed fraction ≈
`d × (4d³(1−d) + d⁴)` ≈ **0.002, 0.03, 0.19** at d = 0.15, 0.31, 0.53. Direction
matches Kim, but the curve bends upward while Kim fit a straight line through only a
few points. Report this honestly.

## Decisions made

1. Simple "≥ 2 healthy neighbors" compensation rule (not per-podocyte capacity).
2. Keep a simple time loop in v1.
3. Wrap-around grid.
4. Clustered = one grown patch.
