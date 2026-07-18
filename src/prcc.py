"""Explicit Partial Rank Correlation Coefficient (PRCC) implementation.

PRCC is the Pearson correlation between two sets of rank-regression residuals:
the ranks of a parameter and of the response are each adjusted for the ranks of
all other parameters.  It measures an adjusted monotonic association, not
causality.  Strong non-monotonicity should be investigated with scatter plots.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

import numpy as np
import pandas as pd
from scipy import stats


def _as_finite_inputs(
    parameters: pd.DataFrame | np.ndarray,
    response: pd.Series | Sequence[float] | np.ndarray,
) -> tuple[np.ndarray, np.ndarray, list[str]]:
    if isinstance(parameters, pd.DataFrame):
        names = [str(column) for column in parameters.columns]
        matrix = parameters.to_numpy(dtype=float)
    else:
        matrix = np.asarray(parameters, dtype=float)
        if matrix.ndim != 2:
            raise ValueError("parameters debe ser una matriz bidimensional")
        names = [f"x{index + 1}" for index in range(matrix.shape[1])]
    values = np.asarray(response, dtype=float).reshape(-1)
    if matrix.ndim != 2 or matrix.shape[0] != values.size:
        raise ValueError("X e Y deben contener el mismo número de observaciones")
    if matrix.shape[1] < 1:
        raise ValueError("X debe contener al menos un parámetro")
    if matrix.shape[0] <= matrix.shape[1] + 2:
        raise ValueError("Se requieren más observaciones para controlar los parámetros")
    if not np.isfinite(matrix).all() or not np.isfinite(values).all():
        raise ValueError("PRCC no admite NaN ni valores infinitos")
    if np.any(np.ptp(matrix, axis=0) == 0) or np.ptp(values) == 0:
        raise ValueError("Cada parámetro y la salida deben presentar variación")
    return matrix, values, names


def _residualise(target: np.ndarray, controls: np.ndarray) -> np.ndarray:
    """OLS residuals with an intercept, using a stable least-squares solver."""

    if controls.shape[1] == 0:
        return target - target.mean()
    design = np.column_stack((np.ones(target.size), controls))
    coefficients, *_ = np.linalg.lstsq(design, target, rcond=None)
    return target - design @ coefficients


def _prcc_coefficients(matrix: np.ndarray, values: np.ndarray) -> np.ndarray:
    ranked_x = np.apply_along_axis(stats.rankdata, 0, matrix)
    ranked_y = stats.rankdata(values)
    coefficients = np.empty(matrix.shape[1], dtype=float)
    for index in range(matrix.shape[1]):
        controls = np.delete(ranked_x, index, axis=1)
        residual_x = _residualise(ranked_x[:, index], controls)
        residual_y = _residualise(ranked_y, controls)
        denominator = np.linalg.norm(residual_x) * np.linalg.norm(residual_y)
        coefficients[index] = (
            np.dot(residual_x, residual_y) / denominator if denominator > 0 else np.nan
        )
    return np.clip(coefficients, -1.0, 1.0)


def benjamini_hochberg(p_values: Sequence[float]) -> np.ndarray:
    """Return false-discovery-rate adjusted p-values in original order."""

    values = np.asarray(p_values, dtype=float)
    if values.ndim != 1 or np.any((values < 0) | (values > 1) | ~np.isfinite(values)):
        raise ValueError("Los p-values deben ser números finitos entre cero y uno")
    order = np.argsort(values)
    ranked = values[order]
    adjusted_ranked = ranked * len(values) / np.arange(1, len(values) + 1)
    adjusted_ranked = np.minimum.accumulate(adjusted_ranked[::-1])[::-1]
    adjusted = np.empty_like(adjusted_ranked)
    adjusted[order] = np.clip(adjusted_ranked, 0.0, 1.0)
    return adjusted


def _fisher_interval(
    coefficient: float, n_observations: int, n_controls: int, alpha: float
) -> tuple[float, float]:
    """Fisher-z interval for a partial correlation.

    The approximate standard error is ``1/sqrt(n - k - 3)``, where ``k`` is
    the number of controlled variables.  This approximation is suitable away
    from tiny samples and the exact boundaries ±1.
    """

    effective = n_observations - n_controls - 3
    if effective <= 0:
        return np.nan, np.nan
    clipped = float(np.clip(coefficient, -1 + 1e-12, 1 - 1e-12))
    critical = stats.norm.ppf(1 - alpha / 2)
    centre = np.arctanh(clipped)
    half_width = critical / np.sqrt(effective)
    return tuple(np.tanh([centre - half_width, centre + half_width]))  # type: ignore[return-value]


def _bootstrap_intervals(
    matrix: np.ndarray,
    values: np.ndarray,
    alpha: float,
    n_bootstrap: int,
    seed: int,
) -> tuple[np.ndarray, np.ndarray]:
    if n_bootstrap < 100:
        raise ValueError("n_bootstrap debe ser al menos 100")
    rng = np.random.default_rng(seed)
    estimates = np.full((n_bootstrap, matrix.shape[1]), np.nan)
    for iteration in range(n_bootstrap):
        indices = rng.integers(0, matrix.shape[0], size=matrix.shape[0])
        try:
            estimates[iteration] = _prcc_coefficients(matrix[indices], values[indices])
        except (ValueError, np.linalg.LinAlgError):
            continue
    valid_counts = np.sum(np.isfinite(estimates), axis=0)
    if np.any(valid_counts < max(30, n_bootstrap // 2)):
        raise RuntimeError("Demasiadas réplicas bootstrap degeneradas para estimar el IC")
    return (
        np.nanquantile(estimates, alpha / 2, axis=0),
        np.nanquantile(estimates, 1 - alpha / 2, axis=0),
    )


def calculate_prcc(
    parameters: pd.DataFrame | np.ndarray,
    response: pd.Series | Sequence[float] | np.ndarray,
    *,
    alpha: float = 0.05,
    ci_method: Literal["fisher", "bootstrap"] = "fisher",
    n_bootstrap: int = 1000,
    seed: int = 2026,
    adjust_p_values: bool = True,
) -> pd.DataFrame:
    """Calculate PRCC, significance tests, and confidence intervals.

    The t test uses ``df = n - p - 1`` because each coefficient controls the
    other ``p - 1`` parameters.  Confidence intervals are either the documented
    Fisher-z partial-correlation approximation or percentile bootstrap intervals.
    """

    if not 0 < alpha < 1:
        raise ValueError("alpha debe estar entre cero y uno")
    matrix, values, names = _as_finite_inputs(parameters, response)
    coefficients = _prcc_coefficients(matrix, values)
    if not np.isfinite(coefficients).all():
        raise ValueError("No fue posible calcular PRCC; revise colinealidad o empates")

    degrees_of_freedom = matrix.shape[0] - matrix.shape[1] - 1
    denominator = np.maximum(1.0 - coefficients**2, np.finfo(float).tiny)
    t_statistics = coefficients * np.sqrt(degrees_of_freedom / denominator)
    p_values = 2 * stats.t.sf(np.abs(t_statistics), degrees_of_freedom)

    if ci_method == "fisher":
        intervals = np.array(
            [
                _fisher_interval(value, matrix.shape[0], matrix.shape[1] - 1, alpha)
                for value in coefficients
            ]
        )
        lower, upper = intervals[:, 0], intervals[:, 1]
    elif ci_method == "bootstrap":
        lower, upper = _bootstrap_intervals(
            matrix, values, alpha, n_bootstrap, seed
        )
    else:
        raise ValueError("ci_method debe ser 'fisher' o 'bootstrap'")

    adjusted = benjamini_hochberg(p_values) if adjust_p_values else p_values.copy()
    result = pd.DataFrame(
        {
            "parameter": names,
            "prcc": coefficients,
            "abs_prcc": np.abs(coefficients),
            "sign": np.select(
                [coefficients > 0, coefficients < 0],
                ["positive", "negative"],
                default="zero",
            ),
            "t_statistic": t_statistics,
            "degrees_of_freedom": degrees_of_freedom,
            "p_value": p_values,
            "p_value_adjusted": adjusted,
            "ci_lower": lower,
            "ci_upper": upper,
            "ci_method": ci_method,
            "significant": adjusted < alpha,
            "n_observations": matrix.shape[0],
        }
    )
    return result.sort_values("abs_prcc", ascending=False, ignore_index=True)


compute_prcc = calculate_prcc
