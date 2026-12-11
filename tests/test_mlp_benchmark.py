import numpy as np
import pandas as pd
from scipy.optimize import check_grad

from msba_dsp.models.walk_forward import Groups
from msba_dsp.research import mlp_benchmark as mlp


def test_listwise_network_gradient_with_firm_effects():
    rng = np.random.default_rng(42)
    X = rng.normal(size=(5, 3))
    groups = Groups(pd.DataFrame({"selection_id": ["a", "a", "b", "b", "b"], "winner": [1, 0, 0, 1, 0]}))
    codes = np.array([0, 1, 1, 0, 2])
    theta = rng.normal(0, .2, size=3 * 4 + 2 * 4 + 3)
    args = (X, codes, 3, groups, 4, 10.)
    error = check_grad(lambda t: mlp.objective(t, *args)[0],
                       lambda t: mlp.objective(t, *args)[1], theta)
    assert error < 1e-5


def test_ensemble_probabilities_normalize_and_handle_unseen_firm(monkeypatch):
    monkeypatch.setattr(mlp, "SEEDS", (42,))
    rows = []
    for i in range(6):
        for j in range(2):
            rows.append(dict(selection_id=str(i), firm_id=str(j), winner=int(j == i % 2),
                             prior_wins=j + i, prior_finals=i + 2, prior_grade_wins=j,
                             decay_wins_h5=float(i), nearby_25=float(j)))
    train = pd.DataFrame(rows)
    test = train.iloc[:2].copy()
    test.loc[test.index[1], "firm_id"] = "unseen"
    diagnostics = []
    losses, p = mlp.fit_predict(train, test, 4, 10., diagnostics, "test")
    assert np.isfinite(losses).all()
    np.testing.assert_allclose(p.sum(), 1., atol=1e-12)
    assert diagnostics[0]["success"]
    repeat_loss, repeat_p = mlp.fit_predict(train, test, 4, 10., [], "repeat")
    np.testing.assert_array_equal(losses, repeat_loss)
    np.testing.assert_array_equal(p, repeat_p)
