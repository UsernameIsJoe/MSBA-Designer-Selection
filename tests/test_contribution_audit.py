import numpy as np
import pandas as pd
from msba_dsp.research import contribution_audit as ca


def frame():
    return pd.DataFrame({
        "prior_wins": [1, 2], "prior_finals": [3, 4], "prior_grade_wins": [0, 1],
        "decay_wins_h5": [.5, 1.], "nearby_25": [.2, .8],
    })


def test_removal_keeps_remaining_feature_order():
    full = ca.design(frame(), (5, 25, "no_firm_effects"))
    assert full.shape == (2, 5)
    for j, feature in enumerate(ca.FEATURES):
        np.testing.assert_array_equal(ca.design(frame(), (5, 25, "without_" + feature)), np.delete(full, j, axis=1))
    np.testing.assert_array_equal(ca.design(frame(), (5, 25, "simple")), full[:, [0, 4]])


def test_removed_features_do_not_keep_redundant_scale_searches():
    assert len(ca.grid_for("simple")) == 21
    assert len(ca.grid_for("no_firm_effects")) == 63
    assert len(ca.grid_for("without_decayed_wins")) == 84
    assert len(ca.grid_for("without_nearby_wins")) == 84


def test_gate_requires_adjusted_evidence_and_same_direction_long_window():
    data = pd.DataFrame({
        "window": ["2019-2026", "2014-2026"],
        "variant": ["simple", "simple"], "simultaneous_lo": [.01, -.01],
        "gain_vs_full": [.03, -.001],
    })
    assert ca.decision_gate(data)["proceed_to_error_analysis"]
    data.loc[1, "gain_vs_full"] = .001
    assert not ca.decision_gate(data)["proceed_to_error_analysis"]
    data.loc[0, "simultaneous_lo"] = -.001
    assert ca.decision_gate(data)["proceed_to_error_analysis"]
