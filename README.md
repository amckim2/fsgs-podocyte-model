Live app: https://fsgs-podocyte-model-etaeuzzvhhb2gnapppjfzpv.streamlit.app/

# Modeling Podocyte Depletion and Focal Segmental Glomerulosclerosis

02-120 Programming for Scientists, CMU, Fall 2026, final project.

- **Live app:** https://fsgs-podocyte-model-etaeuzzvhhb2gnapppjfzpv.streamlit.app/
- **Video demo:** https://youtu.be/2YjqfZg_J-w

## Scientific question

How do the **amount** and the **spatial pattern** of podocyte loss affect how much
of a glomerulus becomes scarred (sclerotic)? In particular: at the *same* total
podocyte loss, does it matter whether the lost podocytes are scattered randomly or
clustered together?

## Background

The kidney filters blood in tiny capillary knots called **glomeruli**. **Podocytes**
are specialized cells that wrap around these capillaries and form part of the
filter. In **focal segmental glomerulosclerosis (FSGS)**, some glomeruli (*focal*)
develop scarring in part of the glomerulus (*segmental*). One leading idea is that
FSGS starts when too many podocytes are lost.

My main reference is:

> Kim YH, Goyal M, Kurnit D, Wharram B, Wiggins J, Holzman L, Kershaw D, Wiggins R.
> Podocyte depletion and glomerulosclerosis have a direct relationship in the
> PAN-treated rat. *Kidney Int.* 2001;60(3):957-68.
> doi:10.1046/j.1523-1755.2001.060003957.x

Kim et al. injected rats with PAN (puromycin aminonucleoside), a drug that injures
podocytes, and found that more podocyte loss went with more sclerosis. My notes on
the paper are in [`notes/kim2001.md`](notes/kim2001.md).

## How the model works

The model simulates **one glomerulus**, so it covers the *segmental* part of FSGS
only.

1. **Grid.** The glomerular surface is a flat **40 × 40 grid** (1,600 sites). Each
   site is one podocyte's normal territory. Neighbors are up, down, left and right,
   with no wraparound, so interior sites have 4 neighbors, edge sites 3, and corners 2.
2. **Depletion.** A target fraction `d` of sites loses its podocyte, using one of
   two patterns:
   - **Random:** sites are chosen uniformly at random.
   - **Clustered:** one connected patch, grown outward from a random start site.
   Both patterns always remove exactly `round(d × 1600)` sites, so they can be
   compared fairly.
3. **Coverage rule.** A depleted site is **covered** (compensated by its
   neighbors) if **at least half** of its neighbors still have a podocyte.
   Otherwise it is **uncovered**.
4. **Generations.** In the time-course version, loss builds up evenly over a number
   of **generations** (default 10). A generation is a **relative simulation step,
   not a real day**.
5. **At risk and sclerotic.** An uncovered site is **at risk**. If it stays
   uncovered for **2 generations in a row** (the *sclerosis lag*), it becomes
   **sclerotic**, and it stays sclerotic. Sclerotic sites are the model's predicted
   sclerosis.
6. **Follow-up phase.** After loss reaches the target, the model runs `lag − 1`
   more generations (1 by default) with **no additional podocyte loss**, so the
   last at-risk sites have time to become sclerotic.

So each site is in one of four states: **healthy**, **covered**, **at risk**, or
**sclerotic**.

There are two ways to run the model:
- **One-shot** (`experiment.py`): all loss happens at once, and every uncovered
  site counts as sclerotic. This is the **long-run end state**.
- **Time course** (`timecourse.py`, used by the app): the same loss spread over
  generations, with the lag. After the follow-up phase it ends with **exactly the
  same sclerotic sites** as the one-shot model, so the two agree in the long run.

## What is from the paper and what I assumed

**Literature-supported** (Kim et al. 2001):
- 1, 2, and 3 PAN injections caused about **15%, 31%, and 53%** podocyte loss
  (abstract, p. 957). These are the three depletion levels I test.
- More podocyte loss went with more sclerotic area across those groups (Fig. 9).
- Lost podocytes were not replaced (p. 957).
- Podocyte loss came before sclerosis: loss by day 11, sclerosis by day 45 after
  one injection (p. 962).
- Surviving podocytes spread to cover at most about **1.6×** their normal area
  (Figs. 7–8, p. 964).

**Modeling assumptions** (my choices, not from the paper):
- The flat 40 × 40 square grid, one podocyte per site, 4 neighbors.
- The "at least half of neighbors healthy" coverage rule. This is my reading of
  the 1.6× figure; Kim et al. don't say which podocytes cover a gap.
- Clustered loss as one connected patch growing outward. **Kim et al. never
  measured the spatial pattern of podocyte loss**, so this is the biggest
  assumption in the project.
- Generations as relative steps, loss spread evenly over them, the **2-generation
  sclerosis lag**, and the follow-up phase. The paper shows loss happens before
  sclerosis but gives no way to turn that into model generations.
- Every uncovered site eventually becomes sclerotic, and sclerosis never spreads
  to neighbors.

**Model results** are in the next section. They come from the simulation, so they
are predictions of this model, not evidence about real kidneys.

## Results

20 seeds (0–19) per combination, one-shot model, 40 × 40 grid. The values are
predicted sclerotic fractions (sclerotic sites / all sites), mean ± SD:

| Podocyte loss `d` | Random | Clustered |
|---|---|---|
| 0.15 (Kim: 1 injection) | 0.003 ± 0.001 | 0.125 ± 0.007 |
| 0.31 (Kim: 2 injections) | 0.034 ± 0.005 | 0.278 ± 0.006 |
| 0.53 (Kim: 3 injections) | 0.201 ± 0.008 | 0.494 ± 0.007 |

![Mean ± SD predicted sclerosis vs. depletion](results/fig_sclerosis_vs_depletion.png)

What the model predicts:
- **More loss means more sclerosis** for both patterns, which matches the
  direction Kim et al. found.
- **Clustered loss is much worse than random loss** at every level. Random loss
  leaves most lost sites with healthy neighbors, so they stay covered. A clustered
  patch cuts off its own interior, and only its rim stays covered.
- The gap is largest at low loss. At 15%, clustered loss predicts about 45 times
  more sclerosis than random loss (0.125 vs. 0.003).

![Random vs. clustered grid at d = 0.31, seed 0](results/fig_grids_d0.31_seed0.png)

The full numbers are in `results/comparison_v1_summary.csv` (summary) and
`results/comparison_v1_runs.csv` (all 120 runs, with their parameters).

## How I checked the model

- **Tests:** 257 automated tests (`pytest`). Many use tiny grids (1 × 2, 1 × 3,
  2 × 2, 3 × 3) where I worked out the right answer by hand: which sites are
  covered, which become at risk, and when they become sclerotic.
- **Sanity checks:** no loss gives no sclerosis, and losing every site gives 100%
  sclerosis.
- **Independent math check:** for random loss, I worked out the expected sclerotic
  fraction with probability formulas (in `notes/model_plan_v1.md`): 0.0025, 0.032,
  and 0.199. The simulation gives 0.0028, 0.034, and 0.201.
- **The two versions agree:** with the lag set to 1, the time course matches the
  original no-lag version exactly. With any lag, the final generation matches the
  one-shot result.
- **The app shows the model's numbers:** app tests run the web app headless and
  check that the numbers shown equal the model's output.
- **Compared to Kim et al.:** the model reproduces the **trend** (more loss → more
  sclerosis) at Kim's three levels. It is not fitted to Kim's exact sclerosis
  values.

## Limitations

- **The clustered results don't match Kim et al. at low loss.** At 15% loss, Kim
  et al. describe sclerosis as small (Fig. 7 caption; p. 962), but clustered loss
  predicts about 12.5%. Random loss (0.3%) fits better. I report this instead of
  tuning the model to hide it.
- One glomerulus only, so this models the *segmental* part of FSGS, not the
  *focal* part.
- Kim et al. never measured whether podocyte loss is random or clustered, so the
  random-vs-clustered comparison can't be validated against their data.
- The coverage cutoff, grid shape, lag length, and clustered growth rule are all
  my choices. Different choices could change the numbers.
- A healthy podocyte can help any number of neighbors, which ignores the 1.6× limit
  on how far one podocyte can stretch.
- The lag only **delays** sclerosis. Lost podocytes are never replaced, so an
  uncovered site never becomes covered again. Getting "loss before sclerosis" out
  of the model is built into the rules, so it isn't evidence.
- No spread of sclerosis to neighbors, even though Kim et al. discuss it (p. 966).
- Kim et al. studied rats given a drug, not people with FSGS.

## Running it yourself

You need **Python 3.9–3.12**, but not 3.9.7, which Streamlit doesn't support. The
live app uses 3.12; I developed on 3.9.6.

```bash
git clone https://github.com/amckim2/fsgs-podocyte-model.git
cd fsgs-podocyte-model
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Run the app locally:**

```bash
streamlit run app.py
```

Then open http://localhost:8501. The first time, Streamlit may ask for an email
address; just press Enter to skip.

**Run the tests:**

```bash
python -m pytest
```

**Re-make the results and figures:**

```bash
python experiment.py   # 120-run comparison -> results/*.csv
python visualize.py    # figures -> results/*.png
```

## Files

| File | What it does |
|---|---|
| `grid.py` | The grid and neighbor lookup |
| `depletion.py` | Random and clustered podocyte loss |
| `coverage.py` | The coverage rule |
| `timecourse.py` | Generations, at-risk state, sclerosis lag, follow-up |
| `experiment.py` | The 20-seed random-vs-clustered comparison (one-shot) |
| `visualize.py` | Figures |
| `app.py` | The Streamlit web app |
| `tests/` | Automated tests |
| `notes/` | Paper notes and the model plan, with every decision and its reasoning |
| `journal/` | Claude Code session logs (course build journal) |
