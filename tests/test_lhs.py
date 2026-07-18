import numpy as np
import pandas as pd
import pytest
from scipy import stats

from src.lhs_sampling import DEFAULT_PARAMETER_RANGES, generate_lhs_samples


def test_lhs_dimensions_ranges_and_integer_columns() -> None:
    samples = generate_lhs_samples(n_samples=500, seed=77)

    assert samples.shape == (500, len(DEFAULT_PARAMETER_RANGES) + 1)
    assert samples["sample_id"].tolist() == list(range(500))
    for name, specification in DEFAULT_PARAMETER_RANGES.items():
        assert samples[name].between(specification["min"], specification["max"]).all()
    for name in ("total_flowers", "n_bees", "flowers_examined_per_tick"):
        assert pd.api.types.is_integer_dtype(samples[name])


def test_lhs_is_reproducible_but_seed_sensitive() -> None:
    first = generate_lhs_samples(32, seed=2026)
    second = generate_lhs_samples(32, seed=2026)
    different = generate_lhs_samples(32, seed=2027)
    pd.testing.assert_frame_equal(first, second)
    assert not first.equals(different)


def test_each_continuous_dimension_occupies_every_stratum() -> None:
    ranges = {"x": {"min": -2.0, "max": 3.0, "type": "float"}}
    sample = generate_lhs_samples(40, ranges, seed=5)["x"].to_numpy()
    unit = (sample + 2.0) / 5.0
    strata = np.floor(unit * 40).astype(int)
    assert sorted(strata) == list(range(40))


def test_lhs_has_low_pairwise_rank_association() -> None:
    sample = generate_lhs_samples(500, seed=88).drop(columns="sample_id")
    association = np.abs(stats.spearmanr(sample).statistic - np.eye(sample.shape[1]))
    assert np.nanmax(association) < 0.16


def test_layout_cannot_be_an_lhs_dimension() -> None:
    with pytest.raises(ValueError, match="layout"):
        generate_lhs_samples(10, {"layout": [0, 1]}, seed=1)

