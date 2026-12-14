import numpy as np
import pandas as pd
from msba_dsp.research import error_audit as ea


def frame():
    return pd.DataFrame({
        "selection_id": ["case"] * 3, "selection_year": [2020] * 3,
        "firm_id": ["a", "b", "c"], "original_firm_id": ["a", "b", "c"],
        "firm_raw": ["A", "B", "C"], "winner": [0, 1, 0],
        "project_label": ["School"] * 3, "school_category": ["high"] * 3,
        "prior_wins": [3, 1, 0], "prior_finals": [10, 5, 0],
        "unseen_at_year_fit": [False, False, True],
        "pooled_retuned": [.36, .35, .29], "simple": [.4, .3, .3],
        "no_firm_effects": [.3, .4, .3],
    })


def test_close_runner_up_error_and_model_disagreement():
    row = ea.cases(frame()).iloc[0]
    assert row.winner_probability_rank == 2
    assert row.close_top_two
    assert not row.high_confidence
    assert row.repaired_by_no_firm
    assert not row.all_three_wrong
    assert row.top_two_margin == np.float64(.36 - .35)


def test_confident_third_place_error_shared_across_tiers():
    data = frame()
    data["winner"] = [0, 0, 1]
    data["pooled_retuned"] = [.7, .2, .1]
    row = ea.cases(data).iloc[0]
    assert row.winner_probability_rank == 3
    assert row.high_confidence
    assert row.all_three_wrong


def test_tie_is_not_broken_using_winner_order():
    data = frame()
    data["pooled_retuned"] = [.4, .4, .2]
    expected = ea.cases(data).iloc[0]
    actual = ea.cases(data.sample(frac=1, random_state=42)).iloc[0]
    assert expected.favorite_credit == actual.favorite_credit == .5
    assert actual.favorite == "A"
    assert actual.winner_probability_rank == 1


def test_cohort_errors_are_fractional_and_expected_errors_use_probabilities():
    case = ea.cases(frame())
    summary = ea.grouped_summary(case)
    row = summary.loc[summary.start.eq(2019) & summary.dimension.eq("all")].iloc[0]
    assert row.errors == 1
    assert row.expected_errors == 1 - .36


def test_top_two_coverage_shares_a_tied_boundary_slot():
    data = frame()
    data["pooled_retuned"] = [.5, .25, .25]
    row = ea.cases(data).iloc[0]
    assert row.winner_probability_rank == 2
    assert row.top_two_credit == .5
    assert row.chance_top_two == 2/3
