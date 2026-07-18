"""Generate LaTeX tables strictly from CSV files produced by real executions."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import pandas as pd
from scipy.stats import t as student_t

LOGGER = logging.getLogger(__name__)

LAYOUT_LABELS = {
    "uniform": "uniforme",
    "checkerboard": "tablero",
    "strip": "franjas",
    "cluster": "concentrado",
}

LAYOUT_SHORT_LABELS = {
    "uniform": "Unif.",
    "checkerboard": "Tab.",
    "strip": "Fran.",
    "cluster": "Conc.",
}


def _format_probability(value: float) -> str:
    """Keep very small probabilities visible instead of rounding them to zero."""

    return f"{value:.2e}" if value < 0.0001 else f"{value:.4f}"

TABLE_SPECS = (
    ("base_scenarios.csv", "Resultados de los escenarios base ejecutados", "tab:base-results"),
    ("prcc_results.csv", "Coeficientes de correlación parcial por rangos", "tab:prcc-results"),
    ("aggregated_results.csv", "Resultados agregados entre réplicas", "tab:aggregated-results"),
    ("interaction_bees_female_ratio.csv", "Interacción entre abejas y proporción femenina", "tab:interaction-results"),
    ("failed_runs.csv", "Ejecuciones fallidas", "tab:failed-runs"),
)

MACRO_NAMES = (
    "TablaParametros",
    "TablaCondicionesIniciales",
    "TablaRangosLHS",
    "TablaSalidas",
    "TablaEscenarios",
    "TablaResultadosBase",
    "TablaPRCC",
    "TablaComparacionDisenos",
    "TablaComparacionesPareadas",
    "TablaVerificacion",
    "TablaLimitaciones",
)


def _latex(value: object, *, digits: int = 4) -> str:
    """Format one CSV value safely for a LaTeX cell."""

    if pd.isna(value):
        return "--"
    if isinstance(value, float):
        value = f"{value:.{digits}f}"
    text = str(value)
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
    }
    return "".join(replacements.get(character, character) for character in text)


def _longtable_macro(
    name: str,
    caption: str,
    label: str,
    headings: list[str],
    rows: list[list[object]],
    widths: list[float] | None = None,
) -> str:
    if widths is None:
        column_spec = "l" * len(headings)
    else:
        column_spec = "".join(f"p{{{width:.2f}\\textwidth}}" for width in widths)
    heading_line = " & ".join(_latex(item) for item in headings) + r" \\"
    body = "\n".join(
        " & ".join(_latex(item) for item in row) + r" \\" for row in rows
    )
    return (
        f"\\newcommand{{\\{name}}}{{%\n"
        f"\\begin{{longtable}}{{{column_spec}}}\n"
        f"\\caption{{{caption}}}\\label{{{label}}}\\\\\n"
        "\\toprule\n"
        f"{heading_line}\n"
        "\\midrule\\endfirsthead\n"
        f"\\toprule {heading_line}\n"
        "\\midrule\\endhead\n"
        f"{body}\n"
        "\\bottomrule\n"
        "\\end{longtable}}"
    )


def _placeholder_macro(name: str) -> str:
    readable = re.sub(r"(?<!^)(?=[A-Z])", " ", name.removeprefix("Tabla"))
    return _longtable_macro(
        name,
        f"{readable}; pendiente de ejecución o documentación.",
        f"tab:{name.lower()}",
        ["Estado"],
        [["Pendiente; no se presentan valores inventados."]],
        [0.88],
    )


def _replace_macro(source: str, name: str, replacement: str) -> str:
    pattern = re.compile(
        rf"\\newcommand\{{\\{re.escape(name)}\}}\{{%.*?\\end\{{longtable\}}\}}",
        flags=re.DOTALL,
    )
    if pattern.search(source):
        return pattern.sub(lambda _: replacement, source, count=1)
    return source.rstrip() + "\n\n" + replacement + "\n"


def _base_results_macro(frame: pd.DataFrame) -> str:
    columns = {
        "success": "pollination_success_percentage",
        "pollen": "mean_pollen_received",
        "visits": "total_visits",
    }
    missing = [column for column in ("layout", *columns.values()) if column not in frame]
    if missing:
        raise ValueError(f"base_scenarios.csv carece de columnas: {missing}")
    grouped = frame.groupby("layout", sort=False).agg(
        success=(columns["success"], "mean"),
        success_std=(columns["success"], "std"),
        n=(columns["success"], "count"),
        pollen=(columns["pollen"], "mean"),
        visits=(columns["visits"], "mean"),
    )
    rows = []
    for layout, row in grouped.iterrows():
        critical = student_t.ppf(0.975, row.n - 1) if row.n > 1 else 0.0
        half_width = critical * row.success_std / row.n**0.5 if row.n > 1 else 0.0
        interval = f"[{row.success - half_width:.2f}, {row.success + half_width:.2f}]"
        rows.append([LAYOUT_LABELS.get(layout, layout), int(row.n), row.success, interval, row.pollen, row.visits])
    return _longtable_macro(
        "TablaResultadosBase",
        "Resultados observados de los escenarios base ejecutados.",
        "tab:resultados-base",
        ["Diseño", "n", "Éxito (%)", "IC 95%", "Polen medio", "Visitas medias"],
        rows,
        [0.12, 0.055, 0.12, 0.18, 0.15, 0.16],
    )


def _comparison_macro(frame: pd.DataFrame) -> str:
    response = "pollination_success_percentage"
    grouped = frame.groupby("layout", sort=False)[response].agg(["mean", "std", "count"])
    rows = [
        [LAYOUT_LABELS.get(layout, layout), int(row["count"]), row["mean"], row["std"] if row["count"] > 1 else "--"]
        for layout, row in grouped.iterrows()
    ]
    return _longtable_macro(
        "TablaComparacionDisenos",
        "Comparación descriptiva de diseños a partir de ejecuciones reales.",
        "tab:comparacion",
        ["Diseño", "n", "Media (%)", "DE (%)"],
        rows,
        [0.24, 0.12, 0.22, 0.22],
    )


def _paired_layout_macro(frame: pd.DataFrame) -> str:
    required = {
        "layout_a", "layout_b", "n_blocks", "mean_difference_percentage_points",
        "ci_lower", "ci_upper", "cohens_dz", "p_value_adjusted",
    }
    if missing := required - set(frame):
        raise ValueError(f"layout_pairwise_comparisons.csv carece de columnas: {sorted(missing)}")
    rows = []
    for row in frame.itertuples(index=False):
        interval = f"[{row.ci_lower:.2f}, {row.ci_upper:.2f}]"
        rows.append([
            f"{LAYOUT_SHORT_LABELS.get(row.layout_a, row.layout_a)}--{LAYOUT_SHORT_LABELS.get(row.layout_b, row.layout_b)}",
            int(row.n_blocks), f"{row.mean_difference_percentage_points:.3f}",
            interval, f"{row.cohens_dz:.3f}",
            _format_probability(row.p_value_adjusted),
        ])
    return _longtable_macro(
        "TablaComparacionesPareadas",
        "Contrastes pareados entre diseños mediante bloques de semillas comunes.",
        "tab:layout-paired",
        ["Contraste", "n", "Diferencia", "IC 95%", "d_z", "p ajustado"],
        rows,
        [0.16, 0.05, 0.12, 0.18, 0.10, 0.14],
    )


def _prcc_macro(frame: pd.DataFrame) -> str:
    required = {"parameter", "prcc", "ci_lower", "ci_upper", "p_value_adjusted"}
    if missing := required - set(frame):
        raise ValueError(f"prcc_results.csv carece de columnas: {sorted(missing)}")
    rows = []
    for row in frame.itertuples(index=False):
        parameter = getattr(row, "parameter")
        if "layout" in frame:
            parameter = f"{getattr(row, 'layout')}: {parameter}"
        interval = f"[{getattr(row, 'ci_lower'):.3f}, {getattr(row, 'ci_upper'):.3f}]"
        rows.append([
            parameter, getattr(row, "prcc"), interval,
            _format_probability(getattr(row, "p_value_adjusted")),
        ])
    return _longtable_macro(
        "TablaPRCC",
        "Resultados PRCC calculados sobre las medias entre réplicas.",
        "tab:prcc",
        ["Parámetro", "PRCC", "IC 95%", "p ajustado"],
        rows,
        [0.36, 0.13, 0.18, 0.16],
    )


def dataframe_to_latex_table(
    frame: pd.DataFrame,
    *,
    caption: str,
    label: str,
    max_rows: int | None = None,
) -> str:
    """Render one self-contained table; optional truncation is stated explicitly."""

    data = frame.copy()
    note = ""
    if max_rows is not None and len(data) > max_rows:
        data = data.head(max_rows)
        note = f"\\par\\small Se muestran {max_rows} de {len(frame)} filas; consulte el CSV completo.\n"
    numeric = data.select_dtypes(include="number").columns
    data[numeric] = data[numeric].round(4)
    return (
        data.to_latex(index=False, escape=True, longtable=True, caption=caption, label=label, na_rep="--")
        + note
    )


def generate_results_tables(
    data_dir: str | Path = "data",
    output_path: str | Path = "report/tablas_generadas.tex",
    *,
    max_rows: int = 40,
) -> Path:
    """Preserve ten report macros and replace result macros only when CSVs exist."""

    del max_rows  # Result macros use all rows; the LHS/raw tables are intentionally excluded.
    source = Path(data_dir)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_file():
        content = destination.read_text(encoding="utf-8")
        changed = False
    else:
        content = "% Macros de tablas; resultados pendientes de ejecución.\n\n" + "\n\n".join(
            _placeholder_macro(name) for name in MACRO_NAMES
        )
        changed = True

    base_path = source / "base_scenarios.csv"
    if base_path.is_file():
        base = pd.read_csv(base_path)
        if not base.empty:
            content = _replace_macro(content, "TablaResultadosBase", _base_results_macro(base))
            content = _replace_macro(content, "TablaComparacionDisenos", _comparison_macro(base))
            changed = True
    prcc_path = source / "prcc_results.csv"
    if prcc_path.is_file():
        prcc = pd.read_csv(prcc_path)
        if not prcc.empty:
            content = _replace_macro(content, "TablaPRCC", _prcc_macro(prcc))
            changed = True
    paired_path = source / "layout_pairwise_comparisons.csv"
    if paired_path.is_file():
        paired = pd.read_csv(paired_path)
        if not paired.empty:
            content = _replace_macro(
                content, "TablaComparacionesPareadas", _paired_layout_macro(paired)
            )
            changed = True
    missing_macros = [name for name in MACRO_NAMES if f"\\newcommand{{\\{name}}}" not in content]
    for name in missing_macros:
        content += "\n\n" + _placeholder_macro(name)
        changed = True
    if changed:
        destination.write_text(content.rstrip() + "\n", encoding="utf-8")
    return destination
