"""Latin Hypercube Sampling utilities for the sensitivity experiment.

The crop layout is deliberately absent from the continuous design: layouts are
evaluated as separate scenarios.  Integer parameters are rounded only after the
continuous Latin hypercube has been scaled to the requested bounds.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, TypedDict

import numpy as np
import pandas as pd
from scipy.stats import qmc


class ParameterRange(TypedDict, total=False):
    """Accepted description of one sensitivity parameter."""

    min: float
    max: float
    type: str
    integer: bool


DEFAULT_PARAMETER_RANGES: dict[str, ParameterRange] = {
    "female_proportion": {"min": 0.30, "max": 0.80, "type": "float"},
    "total_flowers": {"min": 200, "max": 700, "type": "int"},
    "n_bees": {"min": 5, "max": 60, "type": "int"},
    "prob_move_base": {"min": 0.05, "max": 0.90, "type": "float"},
    "flowers_examined_per_tick": {"min": 1, "max": 12, "type": "int"},
    "pollen_removal_fraction": {"min": 0.10, "max": 0.80, "type": "float"},
    "pollen_deposition_fraction": {"min": 0.01, "max": 0.20, "type": "float"},
    "grooming_fraction": {"min": 0.01, "max": 0.20, "type": "float"},
}


def _normalise_range(name: str, specification: Any) -> tuple[float, float, bool]:
    """Return ``(lower, upper, is_integer)`` from common YAML representations."""

    if isinstance(specification, Mapping):
        if "bounds" in specification:
            lower, upper = specification["bounds"]
        else:
            try:
                lower, upper = specification["min"], specification["max"]
            except KeyError as exc:
                raise ValueError(f"El rango de {name!r} requiere min y max") from exc
        kind = str(specification.get("type", "")).lower()
        is_integer = bool(specification.get("integer", False)) or kind in {
            "int",
            "integer",
            "entero",
        }
    elif isinstance(specification, (list, tuple)) and len(specification) in {2, 3}:
        lower, upper = specification[:2]
        marker = specification[2] if len(specification) == 3 else False
        is_integer = marker is True or str(marker).lower() in {"int", "integer", "entero"}
    else:
        raise TypeError(
            f"Rango inválido para {name!r}; use min/max, bounds o [min, max]"
        )

    lower_float, upper_float = float(lower), float(upper)
    if not np.isfinite(lower_float) or not np.isfinite(upper_float):
        raise ValueError(f"Los límites de {name!r} deben ser finitos")
    if lower_float >= upper_float:
        raise ValueError(f"El mínimo de {name!r} debe ser menor que el máximo")
    if is_integer and (np.ceil(lower_float) > np.floor(upper_float)):
        raise ValueError(f"El rango de {name!r} no contiene enteros")
    return lower_float, upper_float, is_integer


def normalise_parameter_ranges(
    parameter_ranges: Mapping[str, Any] | None = None,
) -> dict[str, tuple[float, float, bool]]:
    """Validate parameter ranges while preserving their declared order."""

    source = DEFAULT_PARAMETER_RANGES if parameter_ranges is None else parameter_ranges
    if not source:
        raise ValueError("Debe especificarse al menos un parámetro para LHS")
    if "layout" in source:
        raise ValueError("layout es categórico y debe analizarse como escenario separado")
    return {name: _normalise_range(name, spec) for name, spec in source.items()}


def generate_lhs_samples(
    n_samples: int = 500,
    parameter_ranges: Mapping[str, Any] | None = None,
    seed: int = 2026,
) -> pd.DataFrame:
    """Generate a reproducible Latin hypercube in the requested physical ranges.

    SciPy's :class:`~scipy.stats.qmc.LatinHypercube` stratifies every continuous
    dimension in ``[0, 1)``.  Scaling is applied before integer rounding.  As a
    result, integer values can repeat (which is expected when there are more
    samples than distinct integers) while all values remain inside the bounds.
    """

    if isinstance(n_samples, bool) or not isinstance(n_samples, (int, np.integer)):
        raise TypeError("n_samples debe ser un entero")
    if n_samples <= 0:
        raise ValueError("n_samples debe ser mayor que cero")
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)) or seed < 0:
        raise ValueError("seed debe ser un entero no negativo")

    ranges = normalise_parameter_ranges(parameter_ranges)
    names = list(ranges)
    lower = np.array([ranges[name][0] for name in names], dtype=float)
    upper = np.array([ranges[name][1] for name in names], dtype=float)
    unit_sample = qmc.LatinHypercube(d=len(names), seed=int(seed)).random(n=n_samples)
    scaled = qmc.scale(unit_sample, lower, upper)

    frame = pd.DataFrame(scaled, columns=names)
    for name, (minimum, maximum, is_integer) in ranges.items():
        if is_integer:
            rounded = np.rint(frame[name]).clip(np.ceil(minimum), np.floor(maximum))
            frame[name] = rounded.astype("int64")
        else:
            frame[name] = frame[name].clip(minimum, maximum)
    frame.insert(0, "sample_id", np.arange(n_samples, dtype="int64"))
    return frame


def save_lhs_samples(samples: pd.DataFrame, output_path: str | Path) -> Path:
    """Persist an LHS design atomically enough for ordinary local execution."""

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    samples.to_csv(path, index=False)
    return path


# A concise alias is convenient in notebooks and keeps compatibility with early drafts.
latin_hypercube_sample = generate_lhs_samples

