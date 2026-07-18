"""Resampling diagnostics for PRCC stability across sample sizes."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from .prcc import calculate_prcc


def estimate_prcc_stability(
    parameters: pd.DataFrame,
    response: pd.Series | Sequence[float] | np.ndarray,
    *,
    sample_sizes: Sequence[int] = (64, 128, 256, 500),
    n_resamples: int = 50,
    seed: int = 2026,
) -> pd.DataFrame:
    """Estimate how PRCC values change under repeated random subsampling.

    Subsamples are drawn without replacement.  When a requested size equals
    the complete dataset, it is evaluated once and reported as the full-design
    estimate.  This is a convergence diagnostic, not a replacement for new
    independent LHS experiments.
    """

    if parameters.empty:
        raise ValueError("parameters no puede estar vacío")
    values = np.asarray(response, dtype=float).reshape(-1)
    if len(parameters) != values.size:
        raise ValueError("parameters y response deben tener igual longitud")
    if n_resamples < 2:
        raise ValueError("n_resamples debe ser al menos 2")
    sizes = sorted(set(int(size) for size in sample_sizes))
    if not sizes or sizes[0] <= parameters.shape[1] + 2:
        raise ValueError("Los tamaños deben permitir controlar todos los parámetros")
    if sizes[-1] > len(parameters):
        raise ValueError("Un tamaño solicitado excede las observaciones disponibles")

    rng = np.random.default_rng(seed)
    records: list[dict[str, float | int | str]] = []
    for size in sizes:
        repetitions = 1 if size == len(parameters) else n_resamples
        for resample_id in range(repetitions):
            indices = (
                np.arange(len(parameters))
                if size == len(parameters)
                else rng.choice(len(parameters), size=size, replace=False)
            )
            result = calculate_prcc(
                parameters.iloc[indices].reset_index(drop=True), values[indices]
            )
            for row in result.itertuples(index=False):
                records.append(
                    {
                        "sample_size": size,
                        "resample_id": resample_id,
                        "parameter": row.parameter,
                        "prcc": float(row.prcc),
                    }
                )

    estimates = pd.DataFrame.from_records(records)
    summary = (
        estimates.groupby(["sample_size", "parameter"], as_index=False)["prcc"]
        .agg(
            prcc_median="median",
            prcc_q1=lambda values: values.quantile(0.25),
            prcc_q3=lambda values: values.quantile(0.75),
            prcc_min="min",
            prcc_max="max",
            n_resamples="count",
        )
        .sort_values(["parameter", "sample_size"], ignore_index=True)
    )
    return summary
