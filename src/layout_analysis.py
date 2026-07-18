"""Paired statistical comparisons for replicated spatial layouts."""

from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats

from .prcc import benjamini_hochberg


def analyze_paired_layouts(
    results: pd.DataFrame,
    *,
    response: str = "pollination_success_percentage",
    block: str = "seed_block",
    alpha: float = 0.05,
) -> pd.DataFrame:
    """Compare every layout pair within common random-seed blocks."""

    required = {"layout", response, block}
    if missing := required - set(results):
        raise ValueError(f"Faltan columnas para comparación pareada: {sorted(missing)}")
    pivot = results.pivot_table(index=block, columns="layout", values=response, aggfunc="mean")
    if pivot.shape[1] < 2:
        raise ValueError("Se requieren al menos dos diseños")
    records: list[dict[str, float | int | str]] = []
    for layout_a, layout_b in combinations(sorted(pivot.columns), 2):
        paired = pivot[[layout_a, layout_b]].dropna()
        if len(paired) < 2:
            raise ValueError(f"No hay suficientes bloques completos para {layout_a} y {layout_b}")
        difference = paired[layout_a].to_numpy() - paired[layout_b].to_numpy()
        mean_difference = float(difference.mean())
        standard_deviation = float(difference.std(ddof=1))
        standard_error = standard_deviation / np.sqrt(len(difference))
        critical = float(stats.t.ppf(1 - alpha / 2, len(difference) - 1))
        test = stats.ttest_rel(paired[layout_a], paired[layout_b])
        records.append(
            {
                "layout_a": layout_a,
                "layout_b": layout_b,
                "n_blocks": len(difference),
                "mean_difference_percentage_points": mean_difference,
                "ci_lower": mean_difference - critical * standard_error,
                "ci_upper": mean_difference + critical * standard_error,
                "cohens_dz": mean_difference / standard_deviation if standard_deviation > 0 else np.nan,
                "t_statistic": float(test.statistic),
                "p_value": float(test.pvalue),
            }
        )
    frame = pd.DataFrame.from_records(records)
    frame["p_value_adjusted"] = benjamini_hochberg(frame["p_value"])
    frame["significant"] = frame["p_value_adjusted"] < alpha
    return frame.sort_values("p_value_adjusted", ignore_index=True)
