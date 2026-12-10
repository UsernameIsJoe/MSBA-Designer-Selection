import numpy as np
import pandas as pd
import pytest

from msba_dsp.models.walk_forward import Groups, add_decayed_wins, winner_loss


def test_decay_excludes_same_day_and_future_wins():
    frame = pd.DataFrame({
        "firm_id": ["a"] * 4,
        "selection_date": pd.to_datetime(["2020-01-01", "2020-01-01", "2021-01-01", "2022-01-01"]),
        "winner": [1, 1, 0, 1],
    })
    result = add_decayed_wins(frame, [2.0])
    assert result["decay_wins_h2"].iloc[:2].tolist() == [0, 0]
    assert result["decay_wins_h2"].iloc[2] == pytest.approx(2 * 0.5 ** (366 / 365.25 / 2))


def test_stable_choice_probabilities_and_unseen_firm():
    frame = pd.DataFrame({"selection_id": ["a", "a"], "winner": [1, 0]})
    group = Groups(frame)
    assert group.probs(np.array([1000., 1000.])).tolist() == [0.5, 0.5]
    loss, probabilities = winner_loss(
        frame, np.zeros((2, 1)), np.zeros(1), np.array([np.log(3)]), np.array([0, -1])
    )
    np.testing.assert_allclose(probabilities, [0.75, 0.25])
    assert loss[0] == pytest.approx(-np.log(0.75))


def test_rejects_invalid_choice_sets():
    with pytest.raises(ValueError, match="exactly one"):
        Groups(pd.DataFrame({"selection_id": ["a", "a"], "winner": [1, 1]}))
    with pytest.raises(ValueError, match="contiguous"):
        Groups(pd.DataFrame({"selection_id": ["a", "b", "a"], "winner": [1, 1, 0]}))
