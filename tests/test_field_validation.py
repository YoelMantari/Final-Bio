import numpy as np
import pandas as pd
import pytest

from src.field_validation import calculate_validation_metrics, pair_observed_and_simulated


def test_validation_metrics_report_error_and_association() -> None:
    result = calculate_validation_metrics([10, 30, 50], [12, 29, 54])
    assert result["n_observations"] == 3
    assert result["mae"] == pytest.approx(7 / 3)
    assert result["rmse"] > result["mae"]
    assert result["pearson_r"] > 0.99


def test_pair_observed_and_replicated_simulations() -> None:
    observations = pd.DataFrame(
        {
            "observation_id": ["a", "b"],
            "observed_pollination_success_percentage": [20.0, 60.0],
        }
    )
    simulations = pd.DataFrame(
        {
            "observation_id": ["a", "a", "b", "b"],
            "replicate_id": [0, 1, 0, 1],
            "pollination_success_percentage": [18.0, 22.0, 55.0, 65.0],
        }
    )
    paired, metrics = pair_observed_and_simulated(observations, simulations)
    assert np.allclose(paired["predicted_pollination_success_percentage"], [20, 60])
    assert metrics["rmse"] == pytest.approx(0.0)
