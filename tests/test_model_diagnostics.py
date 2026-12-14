import numpy as np
import pandas as pd
import pytest

from msba_dsp.research import model_diagnostics as md


def sample():
    return pd.DataFrame({
        "selection_id": ["a", "a", "b", "b", "b"], "selection_year": [2020] * 5,
        "firm_raw": ["Winner A", "Other A", "Winner B", "Other B", "Third B"],
        "winner": [1, 0, 1, 0, 0], "project_label": ["School A"] * 2 + ["School B"] * 3,
        "school_category": ["high"] * 5, "unseen_at_year_fit": [False] * 5,
        "prior_wins": [1] * 5, "prior_finals": [2] * 5,
        "p": [.5, .5, 1/3, 1/3, 1/3],
    })


def test_tied_predictions_receive_fractional_not_outcome_order_credit():
    frame = sample()
    metrics = md.ranking_metrics(frame, "p")
    np.testing.assert_allclose(metrics.accuracy, [.5, 1/3])
    shuffled = md.ranking_metrics(frame.sample(frac=1, random_state=2), "p").set_index("selection_id")
    np.testing.assert_allclose(shuffled.loc[metrics.selection_id].accuracy, metrics.accuracy)


def test_choice_brier_uses_sum_inside_each_list():
    metrics = md.ranking_metrics(sample(), "p")
    np.testing.assert_allclose(metrics.brier, [.5, 2/3])


def test_probabilities_must_sum_to_one():
    frame = sample()
    frame.loc[0, "p"] = .6
    with pytest.raises(ValueError, match="probabilities"):
        md.ranking_metrics(frame, "p")


def test_tiny_all_success_calibration_bin_not_falsely_certain():
    d = pd.DataFrame({"selection_id": ["a", "b", "c", "d"]})
    table = md.calibration_rows(d, np.full(4, .85), np.ones(4), (0., .8, 1.), 2019, "favorites")
    assert table.observed_rate.iloc[0] == 1
    assert table.rate_lo.iloc[0] < .6
    assert table.gap_lo.iloc[0] < 0


def test_sparse_candidate_boundary_bootstrap_is_flagged():
    d = pd.DataFrame({"selection_id": ["a", "a", "b", "b"]})
    table = md.calibration_rows(d, np.full(4, .1), np.zeros(4), (0., .2, 1.), 2019, "all_finalists")
    assert np.isnan(table.rate_lo.iloc[0])
    assert "boundary" in table.interval_method.iloc[0]


def test_calibration_draws_preserve_selection_clusters():
    d = pd.DataFrame({"selection_id": ["a", "a", "b", "b"]})
    table = md.calibration_rows(d, np.full(4, .5), np.array([1, 0, 1, 0]),
                                (0., 1.), 2019, "all_finalists")
    assert table.rankings.iloc[0] == 2
    assert table.rate_lo.iloc[0] == table.rate_hi.iloc[0] == .5


def test_alias_audit_excludes_future_history_and_joint_ventures():
    frame = pd.DataFrame({
        "selection_date": pd.to_datetime(["2019-01-01", "2021-01-01", "2019-01-01"]),
        "firm_id": ["old", "old", "team"], "winner": [1, 1, 1],
    })
    predictions = pd.DataFrame({
        "selection_id": ["test", "test"], "selection_year": [2020, 2020],
        "selection_date": pd.to_datetime(["2020-01-01"] * 2),
        "firm_id": ["new", "solo"], "firm_raw": ["New suffix", "Solo"],
        "winner": [1, 0], "p_model": [.3, .7], "prior_wins": [0, 0], "prior_finals": [0, 0],
    })
    resolutions = pd.DataFrame({
        "firm_a_id": ["old", "team"], "firm_b_id": ["new", "solo"],
        "in_spelling_pool": [1, 0], "status": ["resolved", "resolved"],
    })
    audit = md.alias_history_audit(frame, predictions, resolutions)
    assert len(audit) == 1
    assert audit.additional_earlier_model_appearances.iloc[0] == 1
    assert audit.additional_earlier_model_wins.iloc[0] == 1
