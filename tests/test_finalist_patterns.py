import numpy as np
import pandas as pd
import pytest
from scipy.optimize import check_grad

from msba_dsp.models.walk_forward import Groups
from msba_dsp.research import finalist_patterns as fp


def sample():
    rows = []
    for i, date in enumerate(["2018-01-01", "2018-02-01", "2018-03-01",
                              "2019-06-01", "2020-01-01", "2020-01-01", "2021-01-01"]):
        rows.append(dict(selection_id=str(i), firm_id="a", winner=int(i % 2 == 0),
                         published_rank=1, selection_date=pd.Timestamp(date),
                         town="Town A", project_label="Town A - Elementary School",
                         school_category="elementary", latitude=42., longitude=-71.))
    return pd.DataFrame(rows)


def test_spacing_distinguishes_regular_from_bunched():
    regular = pd.to_datetime(["2020-01-01", "2020-01-11", "2020-01-21"])
    bunched = pd.to_datetime(["2020-01-01", "2020-01-02", "2020-01-21"])
    assert fp.gap_cv(regular) == (0., 1.)
    assert fp.gap_cv(bunched)[0] > 0
    assert fp.gap_cv(regular[:2]) == (0., 0.)
    assert fp.gap_cv([regular[0]] * 3) == (0., 0.)


def test_cluster_end_is_not_latest_isolated_appearance():
    dates = pd.to_datetime(["2018-01-01", "2018-02-01", "2018-03-01", "2019-06-01"])
    assert fp.last_cluster_end(dates) == np.datetime64("2018-03-01")
    assert fp.last_cluster_end(dates[:2]) is None


def test_same_day_and_future_appearances_are_excluded():
    out = fp.add_features(sample())
    assert out.prior_final_count_check.tolist() == [0, 1, 2, 3, 4, 4, 6]
    assert out.loc[4, "same_district_finals"] == out.loc[5, "same_district_finals"]
    changed = sample()
    changed.loc[changed.selection_date.ge("2021-01-01"), ["winner", "school_category"]] = [0, "high"]
    again = fp.add_features(changed)
    columns = list(fp.BLOCKS["finalist_timing"]) + ["win_gap_cv", "recent_conversion", "nearby_same_grade_10"]
    np.testing.assert_array_equal(out.loc[:5, columns], again.loc[:5, columns])


def test_recent_conversion_counts_only_trailing_exposure():
    frame = sample()
    frame.loc[6, "selection_date"] = pd.Timestamp("2026-01-01")
    out = fp.add_features(frame)
    assert out.loc[6, "recent_conversion"] == pytest.approx(np.log(.5))


def test_unknown_grade_never_gets_nearby_same_grade_credit():
    frame = sample()
    frame["school_category"] = "unknown"
    out = fp.add_features(frame)
    assert (out.nearby_same_grade_10 == 0).all()


def test_regional_client_is_not_host_town_client():
    regional = type("Row", (), {"project_label": "Minuteman Regional Vocational Technical School - Lexington, MA", "town": "Lexington"})
    local = type("Row", (), {"project_label": "Lexington High School", "town": "Lexington"})
    assert fp.district_key(regional) != fp.district_key(local)
    r1 = type("Row", (), {"project_label": "Spencer-East Brookfield RSD - David Prouty High School", "town": "Spencer"})
    r2 = type("Row", (), {"project_label": "Spencer-East Brookfield Regional School District - David Prouty High School", "town": "Spencer"})
    assert fp.district_key(r1) == fp.district_key(r2)


def test_group_specific_ridge_gradient():
    rng = np.random.default_rng(11)
    X = rng.normal(size=(5, 7))
    codes = np.array([0, 1, 0, 2, 1])
    groups = Groups(pd.DataFrame({"selection_id": ["a", "a", "b", "b", "b"], "winner": [1, 0, 0, 1, 0]}))
    theta = rng.normal(size=10)
    penalties = np.array([1.] * 5 + [3.] * 2)
    args = X, codes, 3, groups, penalties, 4.
    assert check_grad(lambda t: fp.objective(t, *args)[0], lambda t: fp.objective(t, *args)[1], theta) < 1e-5


def test_summary_compares_all_candidates_to_same_baseline():
    losses = pd.DataFrame({"year": [2019, 2020], "baseline": [1., 1.2]})
    for model in fp.MODELS[1:]:
        losses[model] = losses.baseline - .1
    summary = fp.summarize(losses)
    assert np.allclose(summary.loc[summary.model.ne("baseline"), "gain"], .1)
    assert (summary.simultaneous_lo <= summary.gain).all()
    assert (summary.simultaneous_hi >= summary.gain).all()
