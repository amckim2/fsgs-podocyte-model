"""Tests for app.py, using Streamlit's built-in headless tester (no browser).

Strategy: run the app with default and changed inputs, check it raises no
errors, and check that the numbers it SHOWS equal run_lagged_time_course
computed independently for the same inputs and generation. Looks are checked by eye.
"""

import pytest
from streamlit.testing.v1 import AppTest

from timecourse import run_lagged_time_course

KEYS = ["fraction_depleted", "fraction_covered", "fraction_at_risk",
        "fraction_sclerotic"]


def run_app(generation=None, **inputs):
    """Run app.py headless, optionally changing sidebar inputs and the slider.

    inputs may include pattern, fraction, seed, n_generations, lag.
    """
    at = AppTest.from_file("app.py", default_timeout=30)
    at.run()
    for key, value in inputs.items():
        if key == "pattern":
            at.radio(key="pattern").set_value(value)
        elif key == "fraction":
            at.selectbox(key="fraction").set_value(value)
        else:
            at.number_input(key=key).set_value(value)
    at.run()
    if generation is not None:
        at.slider[0].set_value(generation)
        at.run()
    return at


def shown_values(at):
    """Return the four metric values shown in the app, as floats."""
    return [float(metric.value) for metric in at.metric]


def expected_values(pattern, fraction, seed, n_generations, lag, generation):
    """Compute the same four fractions directly, rounded as the app shows them."""
    records = run_lagged_time_course(fraction, seed, pattern=pattern,
                                     n_generations=n_generations, lag=lag)["records"]
    return [round(records[generation][key], 4) for key in KEYS]


def test_app_default_inputs_run_without_errors():
    at = run_app()
    assert not at.exception
    assert len(at.metric) == 4


def test_app_defaults_show_final_follow_up_generation():
    # Defaults: random, 0.31, seed 0, 10 generations, lag 2 -> slider 0-11, at 11.
    at = run_app()
    assert at.slider[0].min == 0 and at.slider[0].max == 11
    assert at.slider[0].value == 11
    assert shown_values(at) == expected_values("random", 0.31, 0, 10, 2, 11)
    assert any("Follow-up phase" in text.value for text in at.markdown)


def test_app_mid_generation_shows_that_generation():
    at = run_app(generation=5, pattern="clustered")
    assert not at.exception
    assert shown_values(at) == expected_values("clustered", 0.31, 0, 10, 2, 5)
    assert any("Depletion phase: generation 5 of 10" in text.value
               for text in at.markdown)


def test_app_generation_zero_is_all_healthy():
    at = run_app(generation=0)
    assert shown_values(at) == [0.0, 0.0, 0.0, 0.0]


@pytest.mark.parametrize("inputs, generation", [
    ({"pattern": "clustered", "fraction": 0.15, "seed": 3}, 4),
    ({"pattern": "clustered", "fraction": 0.53, "n_generations": 6, "lag": 3}, 8),
    ({"pattern": "random", "fraction": 0.53, "seed": 123, "lag": 1}, 10),
])
def test_app_shows_same_numbers_as_model(inputs, generation):
    at = run_app(generation=generation, **inputs)
    assert not at.exception
    full = {"pattern": "random", "fraction": 0.31, "seed": 0,
            "n_generations": 10, "lag": 2, **inputs}
    assert shown_values(at) == expected_values(full["pattern"], full["fraction"],
                                               full["seed"], full["n_generations"],
                                               full["lag"], generation)


def test_slider_range_includes_follow_up_generations():
    # 6 depletion generations + (lag 3 - 1) follow-ups -> last generation 8.
    at = run_app(n_generations=6, lag=3)
    assert at.slider[0].max == 8


def test_lag_1_has_no_follow_up():
    at = run_app(lag=1)
    assert at.slider[0].max == 10


def test_app_shows_video_link():
    at = run_app()
    assert any("https://youtu.be/2YjqfZg_J-w" in md.value for md in at.markdown)
