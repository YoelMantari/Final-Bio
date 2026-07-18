import numpy as np
import pandas as pd
import pytest

from src.prcc import benjamini_hochberg, calculate_prcc


def test_prcc_recovers_signed_synthetic_effects() -> None:
    rng = np.random.default_rng(1234)
    n = 800
    x1, x2, irrelevant = rng.normal(size=(3, n))
    response = 3.0 * x1 - 2.0 * x2 + rng.normal(scale=1.0, size=n)
    result = calculate_prcc(
        pd.DataFrame({"x1": x1, "x2": x2, "irrelevant": irrelevant}), response
    ).set_index("parameter")

    assert result.loc["x1", "prcc"] > 0.75
    assert result.loc["x2", "prcc"] < -0.65
    assert abs(result.loc["irrelevant", "prcc"]) < 0.10
    assert result.loc["x1", "ci_lower"] > 0
    assert result.loc["x2", "ci_upper"] < 0


def test_prcc_controls_a_confounding_parameter() -> None:
    rng = np.random.default_rng(91)
    driver = rng.normal(size=500)
    proxy = driver + rng.normal(scale=0.15, size=500)
    independent = rng.normal(size=500)
    response = driver + rng.normal(scale=0.15, size=500)
    result = calculate_prcc(
        pd.DataFrame({"driver": driver, "proxy": proxy, "independent": independent}),
        response,
    ).set_index("parameter")
    assert result.loc["driver", "prcc"] > result.loc["proxy", "prcc"]
    assert abs(result.loc["independent", "prcc"]) < 0.12


def test_bootstrap_intervals_are_finite_and_reproducible() -> None:
    rng = np.random.default_rng(7)
    x = rng.uniform(size=(160, 3))
    y = x[:, 0] - x[:, 1] + rng.normal(scale=0.25, size=160)
    first = calculate_prcc(x, y, ci_method="bootstrap", n_bootstrap=120, seed=8)
    second = calculate_prcc(x, y, ci_method="bootstrap", n_bootstrap=120, seed=8)
    pd.testing.assert_frame_equal(first, second)
    assert first[["ci_lower", "ci_upper"]].notna().all().all()


def test_benjamini_hochberg_is_monotone_in_sorted_order() -> None:
    raw = np.array([0.04, 0.001, 0.20, 0.03])
    adjusted = benjamini_hochberg(raw)
    assert np.all(adjusted >= raw)
    order = np.argsort(raw)
    assert np.all(np.diff(adjusted[order]) >= 0)


def test_prcc_rejects_nan_and_constants() -> None:
    with pytest.raises(ValueError, match="NaN"):
        calculate_prcc(np.array([[1, 2], [2, np.nan], [3, 4], [4, 5], [5, 6], [6, 7]]), np.arange(6))
    with pytest.raises(ValueError, match="variación"):
        calculate_prcc(np.column_stack((np.ones(8), np.arange(8))), np.arange(8))
