from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from msba_dsp.research.budget_location import prepare, distance_miles

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    dates = ["2019-01-01", "2020-01-15", "2020-01-15", "2020-02-01", "2022-01-01"]
    f = pd.DataFrame([
        dict(selection_id=str(i), firm_id="a", winner=1, published_rank=1, selection_date=pd.Timestamp(d))
        for i, d in enumerate(dates)
    ])
    locations = pd.DataFrame({"selection_id": list(map(str, range(5))), "latitude": [42.] * 5, "longitude": [-71.] * 5})
    matches = pd.DataFrame({"selection_id": list(map(str, range(5))), "cost_id": list(map(str, range(5))), "match_status": ["reviewed_name_match"] * 5})
    budgets = pd.DataFrame({"cost_id": list(map(str, range(5))), "firm_id": ["a"] * 5,
                            "total_project_budget": [100.] * 5,
                            "board_month": ["Jan-20", "Jan-20", "Jan-20", "Mar-20", "Jan-23"]})
    return f, locations, matches, budgets


def test_history_uses_strict_dates_and_month_end_approval():
    out = prepare(*fixture())
    assert out.nearby_10.tolist() == [0, 1, 1, 3, 4]
    # January approval dates have only month precision: unavailable until February.
    assert out["budget_0.25"].tolist() == [0, 0, 0, 3, 4]


def test_future_winners_cannot_change_earlier_features():
    f, loc, match, budget = fixture()
    before = prepare(f, loc, match, budget)
    f.loc[f.selection_date.ge("2022-01-01"), "firm_id"] = "b"
    after = prepare(f, loc, match, budget)
    cols = ["budget_0.25", "budget_0.5", "nearby_10", "nearby_25", "nearby_50"]
    np.testing.assert_allclose(before.loc[:3, cols], after.loc[:3, cols])


def test_missing_approval_and_different_designer_not_credited():
    f, loc, match, budget = fixture()
    budget.loc[0, "board_month"] = None
    budget.loc[1, "firm_id"] = "other"
    out = prepare(f, loc, match, budget)
    assert out.loc[3, "budget_0.25"] == 1
    assert not out.loc[0, "budget_history_eligible"]
    assert not out.loc[1, "budget_history_eligible"]


def test_missing_target_budget_has_zero_similarity():
    f, loc, match, budget = fixture()
    match.loc[3, "match_status"] = "unresolved"
    out = prepare(f, loc, match, budget)
    assert not out.loc[3, "budget_available"]
    assert out.loc[3, "budget_0.25"] == 0


def test_distances_are_miles():
    assert distance_miles(42., -71., 42., -71.) == 0
    assert distance_miles(0, 0, 1, 0) == pytest.approx(69.0934, abs=0.001)


def test_saved_extraction_matches_pdf_totals_and_reviewed_columns():
    budgets = pd.read_csv(ROOT / "data/processed/schematic_project_budgets.csv")
    historical = budgets.loc[budgets.source_file.str.contains("Historical")]
    assert len(budgets) == 269
    assert len(historical) == 98
    # The published historical summary prints this exact grand total.
    assert historical.total_project_budget.sum() == 4_788_737_077
    assert historical.board_month.isna().all()
    plains = budgets.loc[budgets.school.eq("Plains ES")].iloc[0]
    assert plains.total_project_budget == 28_183_801
    # A merged budget row on historical page 9 spans four project columns.
    four = historical.loc[historical.page.eq(9)].head(4)
    assert four.total_project_budget.tolist() == [40_561_257, 43_954_901, 128_356_161, 107_727_074]


def test_location_mapping_is_complete_and_matches_census_points():
    loc = pd.read_csv(ROOT / "data/reference/selection_locations.csv")
    gaz = pd.read_csv(ROOT / "data/reference/2025_gaz_cousubs_25.txt", sep="|")
    points = set(zip(gaz.INTPTLAT, gaz.INTPTLONG))
    assert len(loc) == loc.selection_id.nunique() == 273
    assert all((r.latitude, r.longitude) in points for r in loc.itertuples())


def test_m2_design_preserves_all_history_covariates():
    from msba_dsp.models.walk_forward import m1_design
    from msba_dsp.research.budget_location import m2_design

    frame = pd.DataFrame({
        "prior_wins": [0, 3], "prior_finals": [1, 5], "prior_grade_wins": [0, 2],
        "decay_wins_h5": [0., 1.5], "budget_0.25": [0., 0.8], "nearby_10": [0., 1.2],
    })
    np.testing.assert_array_equal(m2_design(frame, (5., None, None)), m1_design(frame, 5.))
    both = m2_design(frame, (5., .25, 10.))
    np.testing.assert_array_equal(both[:, :4], m1_design(frame, 5.))
    np.testing.assert_array_equal(both[:, 4:], [[0., 0.], [.8, 1.2]])


def test_m2_summary_pairs_against_m2_on_identical_rankings():
    from msba_dsp.research.budget_location import summarize

    losses = pd.DataFrame({
        "year": [2019, 2020], "budget_available": [True, False],
        "M2": [1., 1.2], "M2_budget": [.9, 1.1],
        "M2_location": [.8, 1.0], "M2_budget_location": [.7, .9],
    })
    summary = summarize(losses, base="M2")
    row = summary.loc[summary.coverage.eq("all") & summary.model.eq("M2_location")].iloc[0]
    assert row.rankings == 2
    assert row.gain_vs_M2 == pytest.approx(.2)
    assert row.gain_lo == pytest.approx(.2)
    assert row.gain_hi == pytest.approx(.2)
