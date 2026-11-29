"""Streamlit web app: watch one simulated glomerulus over generations.

The app contains NO model logic. It only calls existing functions:
  timecourse.run_lagged_time_course  the simulation, including the four-state
                                     grid snapshot for every generation
  visualize.time_state_figure        draws one snapshot
  visualize.time_course_figure       draws the fractions across generations

Run locally from the project folder with:  streamlit run app.py
"""

import os

import matplotlib.pyplot as plt
import streamlit as st

from grid import GRID_COLS, GRID_ROWS
from timecourse import DEFAULT_LAG, run_lagged_time_course
from visualize import SUMMARY_FIG_PATH, time_course_figure, time_state_figure

APP_DIR = os.path.dirname(os.path.abspath(__file__))

# Kim et al. (2001) depletion levels after 1, 2, 3 PAN injections (abstract, p. 957).
LEVELS = {
    0.15: "0.15 (Kim: 1 injection)",
    0.31: "0.31 (Kim: 2 injections)",
    0.53: "0.53 (Kim: 3 injections)",
}
DEFAULT_GENERATIONS = 10
VIDEO_URL = ""  # TODO: add the final video demo link here

METRICS = [  # (label, record key)
    ("Depleted", "fraction_depleted"),
    ("Covered", "fraction_covered"),
    ("At risk", "fraction_at_risk"),
    ("Sclerotic (predicted sclerosis)", "fraction_sclerotic"),
]


@st.cache_data
def simulate(fraction, seed, pattern, n_generations, lag):
    """Run (and cache) one lagged time course, so moving the slider is instant."""
    return run_lagged_time_course(fraction, seed, pattern=pattern,
                                  n_generations=n_generations, lag=lag)


def sidebar_inputs():
    """Draw the sidebar controls and return them as a dict."""
    st.sidebar.header("Inputs")
    pattern = st.sidebar.radio("Depletion pattern", ["random", "clustered"],
                               key="pattern")
    fraction = st.sidebar.selectbox("Target podocyte depletion fraction",
                                    list(LEVELS), index=1, key="fraction",
                                    format_func=lambda d: LEVELS[d])
    seed = st.sidebar.number_input("Random seed", min_value=0, max_value=1_000_000,
                                   value=0, step=1, key="seed")
    n_generations = st.sidebar.number_input(
        "Depletion generations", min_value=1, max_value=50,
        value=DEFAULT_GENERATIONS, step=1, key="n_generations",
        help="Loss is spread evenly over this many generations. A generation "
             "is a relative simulation step, not a real day.")
    lag = st.sidebar.number_input(
        "Sclerosis lag (generations)", min_value=1, max_value=5,
        value=DEFAULT_LAG, step=1, key="lag",
        help="Modeling assumption: a site becomes sclerotic after being uncovered "
             "for this many generations in a row. 1 = no lag.")
    st.sidebar.caption("Same inputs always give the same simulation. The same seed "
                       "does not mean the same glomerulus across patterns.")
    return {"pattern": pattern, "fraction": fraction, "seed": int(seed),
            "n_generations": int(n_generations), "lag": int(lag)}


def phase_text(record, n_generations):
    """Return a one-line description of a generation's phase."""
    if record["phase"] == "depletion":
        return (f"Depletion phase: generation {record['generation']} of "
                f"{n_generations}.")
    return ("Follow-up phase: no additional podocyte loss; at-risk sites "
            "finish becoming sclerotic.")


def show_time_course(inputs):
    """Show the generation slider, the grid at that generation, and its fractions."""
    result = simulate(inputs["fraction"], inputs["seed"], inputs["pattern"],
                      inputs["n_generations"], inputs["lag"])
    records = result["records"]
    last = len(records) - 1

    st.header("Simulation over generations")
    st.caption("Generations are relative simulation steps, not real days.")
    # The key includes `last`, so the slider resets to the end when its range changes.
    generation = st.slider("Generation", min_value=0, max_value=last, value=last,
                           key=f"generation_{last}")
    record = records[generation]
    st.write(phase_text(record, inputs["n_generations"]))

    left, right = st.columns([3, 2])
    with left:
        title = (f"{inputs['pattern'].capitalize()}, target d = {inputs['fraction']}, "
                 f"seed {inputs['seed']}, generation {generation}")
        fig = time_state_figure(result["states"][generation], title)
        st.pyplot(fig)
        plt.close(fig)
    with right:
        n_sites = GRID_ROWS * GRID_COLS
        for label, key in METRICS:
            count = round(record[key] * n_sites)
            st.metric(label, f"{record[key]:.4f}", help=f"{count} of {n_sites} sites")
        st.caption("Fractions are out of all sites: covered + at risk + sclerotic = "
                   f"depleted. Grid {GRID_ROWS}x{GRID_COLS}, no wraparound.")

    fig = time_course_figure(records, inputs["n_generations"], generation)
    st.pyplot(fig)
    plt.close(fig)
    st.caption("Model result. The vertical line marks the selected generation. "
               "With lag L, the sclerotic fraction equals the total uncovered "
               "fraction (at risk + sclerotic) from L - 1 generations earlier; this "
               "delay is built into the rules, not evidence.")


def show_comparison():
    """Show the saved random-vs-clustered summary figure."""
    st.header("Random vs. clustered across 20 seeds (end state)")
    st.image(os.path.join(APP_DIR, SUMMARY_FIG_PATH))
    st.caption("Model result. Mean ± SD of predicted sclerosis from the one-shot "
               "experiment, 20 seeds per point (seeds 0-19), "
               "results/comparison_v1_summary.csv. After the follow-up phase, the "
               "simulation above ends with exactly these one-shot sclerotic sites.")


def show_assumptions():
    """Show the main assumptions and limitations, with claim labels."""
    st.header("Assumptions and limitations")
    st.markdown("""
- **Literature-supported** (Kim et al. 2001, *Kidney Int* 60:957-968): more podocyte
  loss went with more sclerosis across the 15%, 31%, and 53% groups; repeated
  injections gave more loss, so progressive injury has precedent; podocyte loss came
  before sclerosis (loss by day 11, sclerosis by day 45 after one injection); surviving
  podocytes covered at most about 1.6x their normal area; lost podocytes were not
  replaced.
- **Modeling assumption:** a glomerulus is a flat 40x40 square grid; each site is one
  podocyte's territory; neighbors are up, down, left, right, with no wraparound.
- **Modeling assumption:** a depleted site is *covered* (compensated by its
  neighbors) if at least half of its neighbors are healthy. Otherwise it is
  *uncovered*: *at risk* until the lag has passed, then *sclerotic* (the model's
  predicted sclerosis). The 0.5 cutoff is our reading of the 1.6x figure, not a
  measured value.
- **Modeling assumption:** a **generation is a relative simulation step, not a real
  day**. Loss is spread evenly over the depletion generations.
- **Modeling assumption:** the **sclerosis lag** (default 2 generations): a site
  becomes sclerotic only after being uncovered for that many generations in a row.
  Once sclerotic, it stays sclerotic. Kim et al. show loss before sclerosis but give
  no lag in model generations.
- **Modeling assumption:** the **follow-up phase** (lag - 1 generations) has no
  additional podocyte loss.
- **Modeling assumption:** "clustered" means one connected patch that **grows outward
  from a random start site** over generations. Kim et al. never measured the
  spatial pattern of loss.
- **Limitations:** one glomerulus only (the *segmental* part of FSGS); no spread of
  sclerosis to neighbors; a healthy podocyte can help any number of neighbors.
- **Model result, not evidence about real kidneys:** at the same total loss, clustered
  depletion gives far more predicted sclerosis than random. At d = 0.15, clustered
  loss already predicts about 12.5% sclerosis (random: about 0.3%), while Kim et al.
  describe sclerosis at that level as small (Fig. 7 caption; p. 962). This
  mismatch is reported, not tuned away.
""")


def show_video():
    """Show the video demo link, or a placeholder until it exists."""
    st.header("Video demo")
    if VIDEO_URL:
        st.markdown(f"[Watch the video demo]({VIDEO_URL})")
    else:
        st.info("Video demo link coming soon.")


def main():
    """Lay out the whole page."""
    st.set_page_config(page_title="FSGS Podocyte Depletion Model", layout="wide")
    st.title("Modeling Podocyte Depletion and FSGS")
    st.write("How do the **amount** and **spatial pattern** of podocyte loss affect "
             "predicted glomerulosclerosis? Choose inputs in the sidebar, then move "
             "the generation slider.")

    inputs = sidebar_inputs()
    show_time_course(inputs)
    show_comparison()
    show_assumptions()
    show_video()


main()
