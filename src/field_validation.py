"""Utilities for validating simulated outputs against independent field data."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

REQUIRED_FIELD_COLUMNS = (
    "observation_id",
    "layout",
    "n_bees",
    "female_proportion",
    "observed_pollination_success_percentage",
)


def load_field_observations(path: str | Path) -> pd.DataFrame:
    """Load and validate an empirical observation table without inventing data."""

    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"No existe el archivo de observaciones: {source}")
    frame = pd.read_csv(source)
    missing = [column for column in REQUIRED_FIELD_COLUMNS if column not in frame]
    if missing:
        raise ValueError(f"Faltan columnas empíricas: {', '.join(missing)}")
    if frame.empty:
        raise ValueError("El archivo contiene encabezados, pero ninguna observación empírica")
    if frame["observation_id"].duplicated().any():
        raise ValueError("observation_id debe ser único")
    numeric = ("n_bees", "female_proportion", "observed_pollination_success_percentage")
    for column in numeric:
        frame[column] = pd.to_numeric(frame[column], errors="raise")
    if (frame["n_bees"] < 0).any():
        raise ValueError("n_bees no puede ser negativo")
    if not frame["female_proportion"].between(0, 1).all():
        raise ValueError("female_proportion debe pertenecer a [0, 1]")
    if not frame["observed_pollination_success_percentage"].between(0, 100).all():
        raise ValueError("El porcentaje observado debe pertenecer a [0, 100]")
    return frame


def calculate_validation_metrics(
    observed: pd.Series | np.ndarray,
    predicted: pd.Series | np.ndarray,
) -> dict[str, float | int]:
    """Calculate transparent predictive-error metrics for paired observations."""

    actual = np.asarray(observed, dtype=float).reshape(-1)
    estimate = np.asarray(predicted, dtype=float).reshape(-1)
    if actual.size != estimate.size or actual.size == 0:
        raise ValueError("observed y predicted deben ser pares no vacíos")
    if not np.isfinite(actual).all() or not np.isfinite(estimate).all():
        raise ValueError("Las observaciones y predicciones deben ser finitas")
    error = estimate - actual
    metrics: dict[str, float | int] = {
        "n_observations": int(actual.size),
        "mae": float(np.mean(np.abs(error))),
        "rmse": float(np.sqrt(np.mean(error**2))),
        "bias": float(np.mean(error)),
    }
    if actual.size >= 2 and np.ptp(actual) > 0 and np.ptp(estimate) > 0:
        metrics["pearson_r"] = float(stats.pearsonr(actual, estimate).statistic)
        metrics["spearman_rho"] = float(stats.spearmanr(actual, estimate).statistic)
        denominator = float(np.sum((actual - actual.mean()) ** 2))
        metrics["r_squared_prediction"] = float(1 - np.sum(error**2) / denominator)
    else:
        metrics.update(
            {"pearson_r": np.nan, "spearman_rho": np.nan, "r_squared_prediction": np.nan}
        )
    return metrics


def pair_observed_and_simulated(
    observations: pd.DataFrame,
    simulations: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, float | int]]:
    """Join replicated predictions by observation and evaluate predictive validity."""

    required_simulated = {
        "observation_id",
        "pollination_success_percentage",
        "replicate_id",
    }
    if missing := required_simulated - set(simulations):
        raise ValueError(f"Faltan columnas simuladas: {sorted(missing)}")
    prediction = simulations.groupby("observation_id", as_index=False).agg(
        predicted_pollination_success_percentage=("pollination_success_percentage", "mean"),
        prediction_std=("pollination_success_percentage", "std"),
        n_simulation_replicates=("replicate_id", "nunique"),
    )
    paired = observations.merge(prediction, on="observation_id", how="inner", validate="one_to_one")
    if len(paired) != len(observations):
        raise ValueError("No todas las observaciones tienen una predicción simulada")
    paired["prediction_error"] = (
        paired["predicted_pollination_success_percentage"]
        - paired["observed_pollination_success_percentage"]
    )
    metrics = calculate_validation_metrics(
        paired["observed_pollination_success_percentage"],
        paired["predicted_pollination_success_percentage"],
    )
    return paired, metrics
