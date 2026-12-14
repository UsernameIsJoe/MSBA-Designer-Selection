from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from msba_dsp.models import walk_forward as wf
from msba_dsp.research import alias_sensitivity as alias

ROOT = Path(__file__).resolve().parents[1]


def test_only_reviewed_unambiguous_non_team_pairs_are_pooled():
    pairs = pd.DataFrame({
        "firm_a_id": ["a", "c", "e"], "firm_b_id": ["b", "d", "f"],
        "in_spelling_pool": [1, 1, 1], "joint_venture_line": [0, 1, 0],
        "status": ["resolved", "resolved", "ambiguous"],
    })
    mapping, used = alias.mapping_from_pairs(list("abcdef"), pairs)
    assert mapping["a"] == mapping["b"]
    assert mapping["c"] != mapping["d"]
    assert mapping["e"] != mapping["f"]
    assert len(used) == 1


def test_pooling_collision_fails_instead_of_dropping_a_finalist():
    c = pd.DataFrame({"selection_id": ["x", "x"], "firm_id": ["a", "b"], "in_model_sample": [True, True]})
    with pytest.raises(ValueError, match="duplicate alternatives"):
        alias.rebuild(c, pd.DataFrame(), {"a": "a", "b": "a"})


def source_tables():
    c = pd.read_csv(ROOT / "data/processed/competitors.csv", keep_default_na=False)
    c["rank_num"] = pd.to_numeric(c.rank_num, errors="coerce")
    e = pd.read_csv(ROOT / "data/processed/selection_events.csv", keep_default_na=False)
    return c, e


def test_identity_source_rebuild_exactly_reproduces_frozen_sample():
    c, events = source_tables()
    f = alias.rebuild(c, events, {firm: firm for firm in c.firm_id.unique()})
    original = wf.load(ROOT / "data/processed/model_frame.csv")
    alias.verify_source_rebuild(f, original)
    assert len(f) == 794
    assert f.selection_id.nunique() == 273


def test_documented_suffix_pool_restores_reading_history_without_mutating_source():
    c, events = source_tables()
    original_ids = c.firm_id.copy()
    pairs = pd.read_csv(ROOT / "data/processed/near_duplicate_resolution.csv")
    mapping, used = alias.mapping_from_pairs(c.firm_id.unique(), pairs)
    rebuilt = alias.rebuild(c, events, mapping)
    row = rebuilt.loc[rebuilt.firm_raw.eq("LaVallee Brensinger") & rebuilt.selection_date.eq("2023-11-21")].iloc[0]
    assert row.prior_wins == 1
    assert row.prior_finals == 8
    assert len(used) == 8
    pd.testing.assert_series_equal(c.firm_id, original_ids)


def test_recomputed_nearby_and_decay_histories_exclude_same_day_and_future():
    f = pd.DataFrame({
        "selection_id": ["a", "b", "c", "d"], "firm_id": ["pooled"] * 4,
        "selection_date": pd.to_datetime(["2020-01-01", "2020-01-01", "2021-01-01", "2022-01-01"]),
        "winner": [1, 1, 0, 1],
    })
    loc = pd.DataFrame({"selection_id": ["a", "b", "c", "d"], "latitude": [42.] * 4, "longitude": [-71.] * 4})
    result = alias.histories(f, loc)
    np.testing.assert_array_equal(result.nearby_10, [0, 0, 2, 2])
    np.testing.assert_array_equal(result.decay_wins_h2.iloc[:2], [0, 0])
    assert result.decay_wins_h2.iloc[2] == pytest.approx(2 * .5 ** (366 / 365.25 / 2))
