"""Tests for the lagged time course (timecourse.py, v2) and depletion.choose_sites.

Strategy:
1. Test the lag rule (update_sclerosis) and the state labels (site_states,
   summarize_states) on tiny hand-worked inputs.
2. Run whole simulations on 1 x 2 and 1 x 3 grids small enough to trace by hand.
3. Regression: lag = 1 must reproduce the v1 time course (run_time_course).
4. Cross-checks against independent routes: the shift property (lag only
   delays sclerosis) and the one-shot model's end state (run_one).
5. Properties that must hold for both patterns, e.g. sclerosis never goes away
   and the clustered lost area is always one connected patch.
"""

import pytest

from depletion import choose_sites
from experiment import run_one
from grid import DEPLETED, HEALTHY, get_neighbors, make_grid
from timecourse import (STATE_AT_RISK, STATE_COVERED, STATE_HEALTHY,
                        STATE_SCLEROTIC, run_lagged_time_course, run_time_course,
                        site_states, summarize_states, update_sclerosis)

H, C, R, S = STATE_HEALTHY, STATE_COVERED, STATE_AT_RISK, STATE_SCLEROTIC
PATTERNS = ["random", "clustered"]


# ---------- update_sclerosis: the lag rule on its own ----------

def test_first_uncovered_generation_is_not_yet_sclerotic_with_lag_2():
    streaks, sclerotic = [[0, 0]], set()
    new = update_sclerosis(streaks, sclerotic, covered=[], uncovered=[(0, 0)], lag=2)
    assert streaks == [[1, 0]]
    assert sclerotic == set() and new == []


def test_second_uncovered_generation_becomes_sclerotic_with_lag_2():
    streaks, sclerotic = [[1, 0]], set()
    new = update_sclerosis(streaks, sclerotic, covered=[], uncovered=[(0, 0)], lag=2)
    assert streaks == [[2, 0]]
    assert sclerotic == {(0, 0)} and new == [(0, 0)]


def test_lag_1_makes_uncovered_site_sclerotic_immediately():
    streaks, sclerotic = [[0]], set()
    update_sclerosis(streaks, sclerotic, covered=[], uncovered=[(0, 0)], lag=1)
    assert sclerotic == {(0, 0)}


def test_covered_site_resets_streak():
    # The simulation can never trigger this (healthy neighbors only decrease),
    # so the "consecutive" part of the rule is tested directly here.
    streaks, sclerotic = [[1]], set()
    update_sclerosis(streaks, sclerotic, covered=[(0, 0)], uncovered=[], lag=2)
    assert streaks == [[0]] and sclerotic == set()


def test_sclerotic_site_stays_sclerotic_and_streak_is_frozen():
    streaks, sclerotic = [[2]], {(0, 0)}
    new = update_sclerosis(streaks, sclerotic, covered=[(0, 0)], uncovered=[], lag=2)
    assert sclerotic == {(0, 0)} and streaks == [[2]] and new == []
    new = update_sclerosis(streaks, sclerotic, covered=[], uncovered=[(0, 0)], lag=2)
    assert sclerotic == {(0, 0)} and streaks == [[2]] and new == []


# ---------- site_states and summarize_states ----------

def test_site_states_without_sclerosis_hand_example():
    # [D, D, H]: end site uncovered (0/1 healthy), middle covered (1/2).
    grid = [[DEPLETED, DEPLETED, HEALTHY]]
    assert site_states(grid, set()) == [[R, C, H]]


def test_site_states_marks_sclerotic_sites():
    grid = [[DEPLETED, DEPLETED, HEALTHY]]
    assert site_states(grid, {(0, 0)}) == [[S, C, H]]


def test_site_states_does_not_change_grid():
    grid = [[DEPLETED, DEPLETED, HEALTHY]]
    site_states(grid, {(0, 0)})
    assert grid == [[DEPLETED, DEPLETED, HEALTHY]]


def test_summarize_states_hand_example():
    states = [[H, C], [R, S]]
    assert summarize_states(states) == {
        "fraction_depleted": 0.75, "fraction_covered": 0.25,
        "fraction_at_risk": 0.25, "fraction_sclerotic": 0.25,
        "fraction_uncovered": 0.5,
    }


# ---------- whole simulations small enough to trace by hand ----------

@pytest.mark.parametrize("pattern", PATTERNS)
def test_1x2_lag_2_traced_by_hand(pattern):
    # Lose both sites of [A, B], one per generation, then 1 follow-up generation.
    # gen 0: nothing lost.
    # gen 1: one site lost; its only neighbor is healthy -> 1/1 -> covered.
    # gen 2: both lost; each only neighbor is depleted -> uncovered, streak 1 -> at risk.
    # gen 3 (follow-up, no new loss): streak 2 -> both sclerotic.
    # Which site goes first depends on the seed, so check counts per generation.
    result = run_lagged_time_course(1.0, seed=0, pattern=pattern, n_generations=2,
                                    lag=2, n_rows=1, n_cols=2)
    states = result["states"]
    assert states[0] == [[H, H]]
    assert sorted(states[1][0]) == [C, H]
    assert states[2] == [[R, R]]
    assert states[3] == [[S, S]]
    assert [r["phase"] for r in result["records"]] == \
        ["depletion", "depletion", "depletion", "follow-up"]


@pytest.mark.parametrize("pattern", PATTERNS)
def test_1x2_lag_1_needs_no_follow_up(pattern):
    result = run_lagged_time_course(1.0, seed=0, pattern=pattern, n_generations=2,
                                    lag=1, n_rows=1, n_cols=2)
    assert len(result["states"]) == 3
    assert result["states"][2] == [[S, S]]


@pytest.mark.parametrize("pattern", PATTERNS)
def test_1x2_lag_3_takes_two_follow_ups(pattern):
    result = run_lagged_time_course(1.0, seed=0, pattern=pattern, n_generations=2,
                                    lag=3, n_rows=1, n_cols=2)
    states = result["states"]
    assert len(states) == 5            # generations 0-2 plus 2 follow-ups
    assert states[2] == [[R, R]]       # streak 1
    assert states[3] == [[R, R]]       # streak 2
    assert states[4] == [[S, S]]       # streak 3 -> sclerotic


def test_1x3_clustered_all_at_once_traced_by_hand():
    # Deplete 2 of 3 sites in 1 generation. A connected patch is {0,1} or {1,2}.
    # The patch's END site has only a depleted neighbor -> uncovered -> at risk.
    # The MIDDLE site has 1 of 2 neighbors healthy -> covered (forever: nothing
    # else is lost). Follow-up: the end site becomes sclerotic.
    for seed in range(10):
        result = run_lagged_time_course(2 / 3, seed=seed, pattern="clustered",
                                        n_generations=1, lag=2, n_rows=1, n_cols=3)
        gen1, gen2 = result["states"][1][0], result["states"][2][0]
        assert gen1[1] == C and sorted(gen1) == sorted([R, C, H])
        assert gen2[1] == C and sorted(gen2) == sorted([S, C, H])
        assert gen1.index(R) == gen2.index(S)   # the same site scarred


# ---------- regression: lag = 1 reproduces the v1 time course ----------

@pytest.mark.parametrize("target", [0.15, 0.31, 0.53])
@pytest.mark.parametrize("seed", [0, 1, 2, 42])
def test_lag_1_random_matches_v1_time_course(target, seed):
    old = run_time_course(target, seed)["records"]
    new = run_lagged_time_course(target, seed, pattern="random", lag=1)["records"]
    assert len(new) == len(old)
    for o, n in zip(old, new):
        assert n["generation"] == o["generation"]
        assert n["fraction_depleted"] == o["fraction_depleted"]
        assert n["fraction_covered"] == o["fraction_covered"]
        assert n["fraction_sclerotic"] == o["fraction_uncovered"]  # old sclerosis
        assert n["fraction_at_risk"] == 0.0


# ---------- cross-checks: lag only delays, end state matches one-shot ----------

@pytest.mark.parametrize("pattern", PATTERNS)
@pytest.mark.parametrize("lag", [2, 3])
@pytest.mark.parametrize("seed", [0, 5])
def test_lag_only_shifts_sclerosis_later(pattern, lag, seed):
    # Uncovered sites never become covered again, so a site first uncovered at
    # generation u becomes sclerotic at u + lag - 1:
    # sclerotic(g) == uncovered(g - (lag - 1)), and 0 before that.
    records = run_lagged_time_course(0.53, seed, pattern=pattern, lag=lag)["records"]
    shift = lag - 1
    for g, record in enumerate(records):
        expected = records[g - shift]["fraction_uncovered"] if g >= shift else 0.0
        assert record["fraction_sclerotic"] == expected


@pytest.mark.parametrize("pattern", PATTERNS)
@pytest.mark.parametrize("target", [0.15, 0.31, 0.53])
def test_final_generation_matches_one_shot_model(pattern, target):
    # After the follow-up, every uncovered site has scarred, so the final
    # sclerotic fraction equals the one-shot experiment's predicted sclerosis.
    for seed in [0, 3]:
        last = run_lagged_time_course(target, seed, pattern=pattern)["records"][-1]
        assert last["fraction_sclerotic"] == run_one(target, pattern, seed)
        assert last["fraction_at_risk"] == 0.0


def test_without_follow_up_last_depletion_generation_is_short_of_one_shot():
    # Why the follow-up is needed: at the last DEPLETION generation (10), some
    # sites are still only at risk, so sclerosis is below the one-shot value.
    records = run_lagged_time_course(0.53, seed=0, pattern="random", lag=2)["records"]
    assert records[10]["fraction_at_risk"] > 0
    assert records[10]["fraction_sclerotic"] < run_one(0.53, "random", 0)


# ---------- properties for both patterns ----------

@pytest.mark.parametrize("pattern", PATTERNS)
def test_record_count_phases_and_parameters(pattern):
    result = run_lagged_time_course(0.31, seed=7, pattern=pattern,
                                    n_generations=5, lag=2, n_rows=3, n_cols=4)
    records = result["records"]
    assert [r["generation"] for r in records] == list(range(7))  # 0-5 + 1 follow-up
    assert [r["phase"] for r in records] == ["depletion"] * 6 + ["follow-up"]
    assert len(result["states"]) == 7
    assert result["parameters"] == {
        "target_fraction": 0.31, "seed": 7, "pattern": pattern,
        "n_generations": 5, "lag": 2, "n_follow_up": 1, "n_rows": 3, "n_cols": 4,
    }


@pytest.mark.parametrize("pattern", PATTERNS)
def test_depletion_follows_schedule_and_stops_in_follow_up(pattern):
    # 0.15 * 1600 = 240 sites over 10 generations = 24 per generation.
    records = run_lagged_time_course(0.15, seed=1, pattern=pattern, lag=3)["records"]
    for g in range(11):
        assert records[g]["fraction_depleted"] == (24 * g) / 1600
    for record in records[11:]:
        assert record["fraction_depleted"] == 240 / 1600


@pytest.mark.parametrize("pattern", PATTERNS)
def test_states_add_up_and_sclerosis_is_permanent(pattern):
    for seed in range(5):
        result = run_lagged_time_course(0.53, seed, pattern=pattern)
        for record in result["records"]:
            parts = (record["fraction_covered"] + record["fraction_at_risk"]
                     + record["fraction_sclerotic"])
            assert parts == pytest.approx(record["fraction_depleted"])
        for before, after in zip(result["states"], result["states"][1:]):
            for row_before, row_after in zip(before, after):
                for state_before, state_after in zip(row_before, row_after):
                    if state_before == S:
                        assert state_after == S


def is_one_connected_patch(states):
    """Test helper: True if all non-healthy sites form one connected patch."""
    lost = {(r, c) for r, row in enumerate(states)
            for c, state in enumerate(row) if state != H}
    if not lost:
        return True
    grid = make_grid(len(states), len(states[0]))
    start = next(iter(lost))
    seen, to_visit = {start}, [start]
    while to_visit:
        row, col = to_visit.pop()
        for neighbor in get_neighbors(grid, row, col):
            if neighbor in lost and neighbor not in seen:
                seen.add(neighbor)
                to_visit.append(neighbor)
    return seen == lost


def test_clustered_loss_is_one_connected_patch_every_generation():
    for seed in range(5):
        result = run_lagged_time_course(0.53, seed, pattern="clustered")
        for states in result["states"]:
            assert is_one_connected_patch(states)


def test_clustered_patch_only_grows():
    result = run_lagged_time_course(0.31, seed=2, pattern="clustered")
    for before, after in zip(result["states"], result["states"][1:]):
        for row_before, row_after in zip(before, after):
            for state_before, state_after in zip(row_before, row_after):
                if state_before != H:
                    assert state_after != H


@pytest.mark.parametrize("pattern", PATTERNS)
def test_same_seed_same_result(pattern):
    assert run_lagged_time_course(0.31, 4, pattern=pattern) == \
        run_lagged_time_course(0.31, 4, pattern=pattern)


def test_target_zero_stays_healthy():
    for record in run_lagged_time_course(0.0, seed=1, pattern="clustered")["records"]:
        assert record["fraction_depleted"] == 0.0
        assert record["fraction_sclerotic"] == 0.0


@pytest.mark.parametrize("bad_lag", [0, -1, 1.5])
def test_bad_lag_raises(bad_lag):
    with pytest.raises(ValueError):
        run_lagged_time_course(0.31, seed=1, lag=bad_lag)


def test_bad_pattern_and_generations_raise():
    with pytest.raises(ValueError):
        run_lagged_time_course(0.31, seed=1, pattern="striped")
    with pytest.raises(ValueError):
        run_lagged_time_course(0.31, seed=1, n_generations=0)


# ---------- depletion.choose_sites ----------

def test_choose_sites_matches_pattern_functions():
    from depletion import choose_clustered_sites, choose_random_sites
    grid = make_grid(5, 5)
    assert choose_sites(grid, 0.4, "random", 3) == choose_random_sites(grid, 0.4, 3)
    assert choose_sites(grid, 0.4, "clustered", 3) == choose_clustered_sites(grid, 0.4, 3)


def test_choose_sites_unknown_pattern_raises():
    with pytest.raises(ValueError):
        choose_sites(make_grid(2, 2), 0.5, "striped", 0)
