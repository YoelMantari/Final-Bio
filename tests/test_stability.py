import numpy as np
import pandas as pd
import pytest

from src.stability import estimate_prcc_stability


def test_prcc_stability_recovers_direction_and_requested_sizes() -> None:
    rng = np.random.default_rng(10)
    frame = pd.DataFrame(rng.normal(size=(180, 3)), columns=["x1", "x2", "x3"])
    response = 2 * frame["x1"] - frame["x2"] + rng.normal(scale=0.4, size=len(frame))
    result = estimate_prcc_stability(
        frame, response, sample_sizes=(48, 96, 180), n_resamples=6, seed=11
    )
    assert set(result["sample_size"]) == {48, 96, 180}
    full = result[result["sample_size"] == 180].set_index("parameter")
    assert full.loc["x1", "prcc_median"] > 0
    assert full.loc["x2", "prcc_median"] < 0
    assert (full["n_resamples"] == 1).all()


def test_prcc_stability_rejects_impossible_size() -> None:
    frame = pd.DataFrame(np.arange(60).reshape(20, 3))
    with pytest.raises(ValueError, match="excede"):
        estimate_prcc_stability(frame, np.arange(20), sample_sizes=(30,))
