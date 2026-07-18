"""Print-friendly, original scientific figures generated with Matplotlib only."""

from __future__ import annotations

import logging
import math
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

LOGGER = logging.getLogger(__name__)
FEMALE_COLOR = "#C75B39"
MALE_COLOR = "#32688E"
NEUTRAL_COLOR = "#3D3D3D"
GRID_COLOR = "#D0D0D0"


def save_figure(figure: Figure, output_path: str | Path, *, dpi: int = 300) -> Path:
    """Save a figure with report-quality resolution and close its resources."""

    if dpi < 300:
        raise ValueError("Las figuras del informe requieren al menos 300 dpi")
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(figure)
    return path


def _finish_axes(axis: Axes, *, grid: bool = True) -> None:
    if grid:
        axis.grid(axis="both", color=GRID_COLOR, linewidth=0.6, alpha=0.7)
        axis.set_axisbelow(True)
    axis.spines[["top", "right"]].set_visible(False)


def plot_model_architecture(output_path: str | Path) -> Path:
    """Draw an original schematic of agents, space, and pollen transfer."""

    figure, axis = plt.subplots(figsize=(8.4, 5.1), constrained_layout=True)
    for coordinate in np.arange(-0.5, 7.5, 1):
        axis.axhline(coordinate, color=GRID_COLOR, linewidth=0.7, zorder=0)
        axis.axvline(coordinate, color=GRID_COLOR, linewidth=0.7, zorder=0)
    male = (1.5, 3.6)
    female = (5.7, 2.0)
    bee = (3.6, 3.1)
    axis.scatter(*male, marker="^", s=260, c=MALE_COLOR, edgecolor="black", zorder=3)
    axis.scatter(*female, marker="o", s=240, facecolor="none", edgecolor=FEMALE_COLOR, linewidth=2.5, zorder=3)
    axis.scatter(*bee, marker="h", s=210, c="#E0A928", edgecolor="black", zorder=4)
    axis.annotate(
        "",
        xy=bee,
        xytext=male,
        arrowprops={"arrowstyle": "->", "lw": 1.8, "color": NEUTRAL_COLOR},
    )
    axis.text(2.55, 3.55, "recogida", ha="center", va="bottom", bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5})
    axis.annotate(
        "",
        xy=female,
        xytext=bee,
        arrowprops={"arrowstyle": "->", "lw": 1.8, "color": NEUTRAL_COLOR},
    )
    axis.text(4.65, 2.73, "transporte y depósito", ha="center", va="bottom", bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5})
    axis.text(male[0], male[1] + 0.30, "Flor masculina\n(donante)", ha="center", va="bottom")
    axis.text(*female, "  Flor femenina\n  (receptora)", va="center")
    axis.text(bee[0], bee[1] + 0.35, "Abeja", ha="center")
    axis.set(xlim=(-0.5, 7.5), ylim=(-0.5, 5.5), xlabel="Posición X (celdas)", ylabel="Posición Y (celdas)")
    axis.set_title("Arquitectura conceptual del modelo basado en agentes")
    axis.set_aspect("equal")
    return save_figure(figure, output_path)


def _state_diagram(
    states: Sequence[tuple[str, tuple[float, float]]],
    transitions: Sequence[tuple[str, str, str]],
    title: str,
    output_path: str | Path,
) -> Path:
    figure, axis = plt.subplots(figsize=(7.2, 4.4), constrained_layout=True)
    positions = dict(states)
    for name, (x, y) in states:
        axis.text(
            x,
            y,
            name,
            ha="center",
            va="center",
            fontsize=11,
            bbox={"boxstyle": "round,pad=0.5", "facecolor": "white", "edgecolor": NEUTRAL_COLOR, "linewidth": 1.5},
        )
    transition_pairs = {(source, target) for source, target, _ in transitions}
    for source, target, label in transitions:
        start, end = positions[source], positions[target]
        reciprocal = (target, source) in transition_pairs
        curved = source == target or reciprocal
        curve_radius = 0.20 if curved else 0.0
        axis.annotate(
            "",
            xy=end,
            xytext=start,
            arrowprops={
                "arrowstyle": "->",
                "color": NEUTRAL_COLOR,
                "lw": 1.2,
                "connectionstyle": f"arc3,rad={curve_radius}",
                "shrinkA": 28,
                "shrinkB": 28,
            },
        )
        delta_x, delta_y = end[0] - start[0], end[1] - start[1]
        length = max(float(np.hypot(delta_x, delta_y)), 1e-9)
        normal_x, normal_y = -delta_y / length, delta_x / length
        # Keep transition labels beside arrows instead of on top of state nodes.
        # Reciprocal transitions receive a larger, opposite-side offset.
        offset = 0.16 + (0.18 * length if reciprocal else 0.0)
        label_x = (start[0] + end[0]) / 2 + normal_x * offset
        label_y = (start[1] + end[1]) / 2 + normal_y * offset
        axis.text(
            label_x,
            label_y,
            label,
            ha="center",
            va="center",
            fontsize=9,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.88, "pad": 0.7},
        )
    axis.set_title(title, fontsize=13)
    x_coordinates = [position[0] for _, position in states]
    y_coordinates = [position[1] for _, position in states]
    axis.set(
        xlim=(min(x_coordinates) - 0.8, max(x_coordinates) + 0.8),
        ylim=(min(y_coordinates) - 0.8, max(y_coordinates) + 1.2),
    )
    axis.axis("off")
    return save_figure(figure, output_path)


def plot_flower_states(output_path: str | Path) -> Path:
    states = [("BUD", (0.8, 2.6)), ("OPEN", (3.5, 2.6)), ("POLLINATED\n(indicador)", (6.2, 4.0)), ("CLOSED", (7.8, 2.6))]
    transitions = [
        ("BUD", "OPEN", "tick ≥ apertura"),
        ("OPEN", "POLLINATED\n(indicador)", "polen ≥ umbral"),
        ("POLLINATED\n(indicador)", "CLOSED", "fin de apertura"),
        ("OPEN", "CLOSED", "fin de apertura"),
    ]
    return _state_diagram(states, transitions, "Estados de una flor", output_path)


def plot_bee_states(output_path: str | Path) -> Path:
    states = [
        ("SEARCHING", (1.0, 2.6)),
        ("VISITING", (3.3, 4.0)),
        ("GROOMING", (5.5, 4.0)),
        ("MOVING", (3.3, 1.0)),
        ("INACTIVE", (7.7, 2.6)),
    ]
    transitions = [
        ("SEARCHING", "VISITING", "elección ponderada"),
        ("VISITING", "GROOMING", "tras la visita"),
        ("GROOMING", "SEARCHING", "1 − p(mover)"),
        ("SEARCHING", "MOVING", "sin recurso / p(mover)"),
        ("MOVING", "SEARCHING", "celda destino"),
        ("GROOMING", "MOVING", "p(mover)"),
        ("SEARCHING", "INACTIVE", "fin de actividad"),
    ]
    return _state_diagram(states, transitions, "Estados de una abeja", output_path)


def plot_model_logic(output_path: str | Path) -> Path:
    states = [
        ("INICIALIZAR", (0.0, 3.8)),
        ("ACTUALIZAR\nFLORES", (2.7, 3.8)),
        ("ACTIVAR ABEJAS\nAL AZAR", (5.8, 3.8)),
        ("VISITA Y\nTRANSFERENCIA", (9.0, 3.8)),
        ("ACICALAMIENTO\nY MOVIMIENTO", (9.0, 1.2)),
        ("REGISTRAR\nMÉTRICAS", (5.8, 1.2)),
        ("FINALIZAR", (0.0, 1.2)),
    ]
    transitions = [
        ("INICIALIZAR", "ACTUALIZAR\nFLORES", "tick 0"),
        ("ACTUALIZAR\nFLORES", "ACTIVAR ABEJAS\nAL AZAR", "cada tick"),
        ("ACTIVAR ABEJAS\nAL AZAR", "VISITA Y\nTRANSFERENCIA", "por abeja"),
        ("VISITA Y\nTRANSFERENCIA", "ACICALAMIENTO\nY MOVIMIENTO", "después"),
        ("ACICALAMIENTO\nY MOVIMIENTO", "REGISTRAR\nMÉTRICAS", "fin del tick"),
        ("REGISTRAR\nMÉTRICAS", "ACTUALIZAR\nFLORES", "si quedan ticks"),
        ("REGISTRAR\nMÉTRICAS", "FINALIZAR", "si tick = máximo"),
    ]
    return _state_diagram(states, transitions, "Secuencia temporal del modelo", output_path)


def plot_pollen_transfer(output_path: str | Path) -> Path:
    figure, axis = plt.subplots(figsize=(10.2, 4.2), constrained_layout=True)
    nodes = [
        (0.8, "Flor masculina", "P disponible"),
        (3.0, "Retirada", "r · P disponible"),
        (5.2, "Cuerpo de abeja", "P corporal"),
        (7.4, "Depósito", "d · P corporal"),
        (9.6, "Flor femenina", "P recibido"),
    ]
    for x, heading, detail in nodes:
        axis.text(x, 2.4, f"{heading}\n{detail}", ha="center", va="center", bbox={"boxstyle": "round,pad=0.45", "fc": "white", "ec": NEUTRAL_COLOR})
    for current, following in zip(nodes[:-1], nodes[1:]):
        axis.annotate("", xy=(following[0] - 0.7, 2.4), xytext=(current[0] + 0.7, 2.4), arrowprops={"arrowstyle": "->", "lw": 1.5})
    axis.annotate(
        "Acicalamiento: g · P corporal → polen almacenado (no transferible)",
        xy=(5.2, 1.85),
        xytext=(5.2, 0.6),
        arrowprops={"arrowstyle": "->", "lw": 1.4},
        ha="center",
    )
    axis.set_title("Transferencia y destino del polen (unidades relativas)")
    axis.set(xlim=(-0.2, 10.6), ylim=(0, 3.5))
    axis.axis("off")
    return save_figure(figure, output_path)


def _schematic_layout(layout: str, side: int = 20, female_proportion: float = 0.60) -> np.ndarray:
    count = side * side
    n_male = count - int(round(count * female_proportion))
    y, x = np.indices((side, side))
    rng = np.random.default_rng(2026)
    if layout == "uniform":
        score = rng.random((side, side))
    elif layout == "checkerboard":
        score = (x + y) % 2 + rng.random((side, side)) * 0.2
    elif layout == "strip":
        score = np.minimum(x % 5, 5 - (x % 5)) + rng.random((side, side)) * 0.05
    elif layout == "cluster":
        score = (x - 2.5) ** 2 + (y - side / 2) ** 2 + rng.random((side, side)) * 0.05
    else:
        raise ValueError(f"Layout desconocido: {layout}")
    sexes = np.ones(count, dtype=int)
    sexes[np.argsort(score, axis=None)[:n_male]] = 0
    return sexes.reshape(side, side)


def plot_layout_schematics(output_path: str | Path, *, female_proportion: float = 0.60) -> Path:
    layouts = [("uniform", "Uniforme"), ("checkerboard", "Tablero"), ("strip", "Franjas"), ("cluster", "Grupo concentrado")]
    figure, axes = plt.subplots(2, 2, figsize=(8.4, 8.1), constrained_layout=True, sharex=True, sharey=True)
    for axis, (layout, title) in zip(axes.flat, layouts):
        array = _schematic_layout(layout, female_proportion=female_proportion)
        male_y, male_x = np.where(array == 0)
        female_y, female_x = np.where(array == 1)
        axis.scatter(male_x, male_y, marker="^", s=15, c=MALE_COLOR, label="Masculina")
        axis.scatter(female_x, female_y, marker="o", s=11, facecolor="none", edgecolor=FEMALE_COLOR, linewidth=0.7, label="Femenina")
        axis.set_title(f"{title} (femeninas: {female_proportion:.0%})")
        axis.set_aspect("equal")
        axis.set(xlabel="X (celdas)", ylabel="Y (celdas)")
    handles = [
        Line2D([], [], marker="^", color="none", markerfacecolor=MALE_COLOR, markeredgecolor=MALE_COLOR, label="Masculina", linestyle="none"),
        Line2D([], [], marker="o", color="none", markerfacecolor="none", markeredgecolor=FEMALE_COLOR, label="Femenina", linestyle="none"),
    ]
    figure.legend(handles=handles, loc="outside lower center", ncol=2)
    figure.suptitle("Diseños espaciales con igual abundancia floral")
    return save_figure(figure, output_path)


def _column(frame: pd.DataFrame, alternatives: Sequence[str]) -> str:
    for name in alternatives:
        if name in frame.columns:
            return name
    raise ValueError(f"Falta una columna; se esperaba una de {list(alternatives)}")


def plot_prcc_forest(prcc_results: pd.DataFrame, output_path: str | Path) -> Path:
    """Plot PRCC point estimates and confidence intervals, ordered by magnitude."""

    required = {"parameter", "prcc", "ci_lower", "ci_upper"}
    if missing := required - set(prcc_results):
        raise ValueError(f"Faltan columnas PRCC: {sorted(missing)}")
    data = prcc_results.copy().sort_values("prcc", key=np.abs)
    y = np.arange(len(data))
    values = data["prcc"].to_numpy(float)
    lower = data["ci_lower"].to_numpy(float)
    upper = data["ci_upper"].to_numpy(float)
    figure, axis = plt.subplots(figsize=(8.3, max(4.2, 0.48 * len(data) + 1.5)), constrained_layout=True)
    categories = np.array(["cultivo" if name in {"female_proportion", "total_flowers"} else "abeja" for name in data["parameter"]])
    for category, marker, color in (("cultivo", "s", FEMALE_COLOR), ("abeja", "o", MALE_COLOR)):
        mask = categories == category
        negative_error = np.maximum(values[mask] - lower[mask], 0.0)
        positive_error = np.maximum(upper[mask] - values[mask], 0.0)
        axis.errorbar(values[mask], y[mask], xerr=np.vstack((negative_error, positive_error)), fmt=marker, color=color, ecolor=NEUTRAL_COLOR, capsize=3, label=category.capitalize(), linestyle="none")
    axis.axvline(0, color=NEUTRAL_COLOR, linewidth=1)
    axis.set(xlim=(-1.05, 1.05), yticks=y, yticklabels=data["parameter"], xlabel="PRCC (−1 a 1)", ylabel="Parámetro")
    axis.set_title("Influencia monotónica ajustada sobre el éxito de polinización")
    axis.legend(frameon=False)
    _finish_axes(axis)
    return save_figure(figure, output_path)


def plot_parameter_scatter_grid(
    results: pd.DataFrame,
    parameter_names: Sequence[str],
    output_path: str | Path,
    *,
    response: str = "pollination_success_percentage",
) -> Path:
    """Scatter plots plus binned means for diagnosing monotonicity before PRCC."""

    if response not in results:
        raise ValueError(f"Falta la salida {response!r}")
    parameters = [name for name in parameter_names if name in results]
    if not parameters:
        raise ValueError("No hay parámetros disponibles para los diagramas")
    columns = min(3, len(parameters))
    rows = math.ceil(len(parameters) / columns)
    figure, axes = plt.subplots(rows, columns, figsize=(4.3 * columns, 3.4 * rows), constrained_layout=True, squeeze=False)
    y = pd.to_numeric(results[response], errors="coerce")
    for axis, name in zip(axes.flat, parameters):
        x = pd.to_numeric(results[name], errors="coerce")
        valid = x.notna() & y.notna()
        axis.scatter(x[valid], y[valid], s=10, facecolors="none", edgecolors=MALE_COLOR, alpha=0.45, linewidth=0.6)
        unique = x[valid].nunique()
        if unique > 1:
            bins = min(10, unique)
            grouped = pd.DataFrame({"x": x[valid], "y": y[valid]}).assign(bin=lambda frame: pd.qcut(frame["x"], bins, duplicates="drop")).groupby("bin", observed=True).agg(x=("x", "mean"), y=("y", "mean"))
            axis.plot(grouped["x"], grouped["y"], color=FEMALE_COLOR, marker="s", markersize=4, linewidth=1.5, label="Media por intervalo")
        axis.set(xlabel=name, ylabel="Flores polinizadas (%)")
        axis.set_title(name)
        _finish_axes(axis)
    for axis in axes.flat[len(parameters):]:
        axis.set_visible(False)
    figure.suptitle("Diagnóstico de monotonicidad de parámetros")
    return save_figure(figure, output_path)


def plot_interaction_heatmap(results: pd.DataFrame, output_path: str | Path) -> Path:
    """Plot the observed bee-count × female-proportion experiment."""

    bee_column = _column(results, ["n_bees"])
    female_column = _column(results, ["female_proportion"])
    response = _column(results, ["pollination_success_percentage", "pollination_success_percentage_mean"])
    table = results.pivot_table(index=bee_column, columns=female_column, values=response, aggfunc="mean").sort_index().sort_index(axis=1)
    if table.empty:
        raise ValueError("El experimento de interacción no contiene datos")
    figure, axis = plt.subplots(figsize=(8.7, 5.8), constrained_layout=True)
    image = axis.imshow(table.to_numpy(), origin="lower", aspect="auto", cmap="cividis", vmin=0, vmax=100)
    # Contornos rotulados mantienen la lectura del porcentaje al imprimir en
    # escala de grises; la magnitud no depende únicamente del color.
    contours = axis.contour(
        table.to_numpy(),
        levels=[20, 40, 60, 80],
        colors="black",
        linewidths=0.7,
        origin="lower",
    )
    axis.clabel(contours, inline=True, fontsize=7, fmt="%d%%")
    axis.set(xticks=np.arange(len(table.columns)), xticklabels=[f"{value:.2f}" for value in table.columns], yticks=np.arange(len(table.index)), yticklabels=[str(value) for value in table.index], xlabel="Proporción de flores femeninas", ylabel="Número de abejas")
    axis.set_title("Interacción entre abundancia de abejas y proporción femenina")
    colorbar = figure.colorbar(image, ax=axis)
    colorbar.set_label("Flores femeninas adecuadamente polinizadas (%)")
    return save_figure(figure, output_path)


def plot_layout_comparison(results: pd.DataFrame, output_path: str | Path) -> Path:
    response = _column(results, ["pollination_success_percentage", "pollination_success_percentage_mean"])
    if "layout" not in results:
        raise ValueError("Falta la columna layout")
    grouped = results.groupby("layout")[response].agg(["mean", "std", "count"]).sort_values("mean")
    errors = grouped["std"].fillna(0) / np.sqrt(grouped["count"].clip(lower=1)) * 1.96
    figure, axis = plt.subplots(figsize=(7.8, 4.8), constrained_layout=True)
    positions = np.arange(len(grouped))
    axis.bar(positions, grouped["mean"], yerr=errors, color="white", edgecolor=MALE_COLOR, hatch="///", capsize=4)
    if "seed_block" in results and results["seed_block"].nunique() > 1:
        position_by_layout = {layout: position for position, layout in zip(positions, grouped.index)}
        pivot = results.pivot_table(index="seed_block", columns="layout", values=response, aggfunc="mean")
        for _, row in pivot.iterrows():
            available = [layout for layout in grouped.index if layout in row.index and pd.notna(row[layout])]
            axis.plot(
                [position_by_layout[layout] for layout in available],
                [row[layout] for layout in available],
                color=GRID_COLOR,
                linewidth=0.45,
                alpha=0.45,
                zorder=1,
            )
    # Display every replicate as well as the mean and its approximate 95% CI.
    # A deterministic horizontal offset avoids implying additional randomness.
    for position, layout in zip(positions, grouped.index):
        values = pd.to_numeric(
            results.loc[results["layout"] == layout, response], errors="coerce"
        ).dropna().to_numpy()
        if values.size:
            offsets = np.linspace(-0.16, 0.16, values.size) if values.size > 1 else np.zeros(1)
            axis.scatter(
                position + offsets,
                values,
                s=18,
                facecolors="white",
                edgecolors=FEMALE_COLOR,
                linewidths=0.8,
                alpha=0.85,
                zorder=3,
            )
    axis.set(xticks=positions, xticklabels=grouped.index, ylabel="Flores adecuadamente polinizadas (%)", xlabel="Diseño espacial")
    axis.set_title("Comparación replicada de diseños del cultivo")
    _finish_axes(axis, grid=False)
    axis.grid(axis="y", color=GRID_COLOR, linewidth=0.6)
    return save_figure(figure, output_path)


def plot_prcc_stability(stability: pd.DataFrame, output_path: str | Path, *, top_n: int = 4) -> Path:
    """Plot repeated-subsample PRCC estimates across analysis sample sizes."""

    required = {"sample_size", "parameter", "prcc_median", "prcc_q1", "prcc_q3"}
    if missing := required - set(stability):
        raise ValueError(f"Faltan columnas de estabilidad PRCC: {sorted(missing)}")
    if stability.empty:
        raise ValueError("No hay resultados de estabilidad PRCC")
    largest = stability[stability["sample_size"] == stability["sample_size"].max()].copy()
    chosen = (
        largest.assign(abs_prcc=largest["prcc_median"].abs())
        .nlargest(top_n, "abs_prcc")["parameter"]
        .tolist()
    )
    figure, axis = plt.subplots(figsize=(8.2, 5.0), constrained_layout=True)
    markers = ("o", "s", "^", "D", "v", "P")
    for index, parameter in enumerate(chosen):
        group = stability[stability["parameter"] == parameter].sort_values("sample_size")
        x = group["sample_size"].to_numpy(dtype=float)
        median = group["prcc_median"].to_numpy(dtype=float)
        lower = group["prcc_q1"].to_numpy(dtype=float)
        upper = group["prcc_q3"].to_numpy(dtype=float)
        color = MALE_COLOR if index % 2 == 0 else FEMALE_COLOR
        axis.plot(x, median, marker=markers[index % len(markers)], color=color, label=parameter)
        axis.fill_between(x, lower, upper, color=color, alpha=0.12)
    axis.axhline(0, color=NEUTRAL_COLOR, linewidth=0.9)
    sizes = sorted(stability["sample_size"].unique())
    axis.set(
        xticks=sizes,
        xlabel="Número de configuraciones LHS incluidas",
        ylabel="PRCC (mediana; banda IQR de submuestras)",
        ylim=(-1, 1),
    )
    axis.set_title("Estabilidad de los principales PRCC por remuestreo")
    axis.legend(frameon=False, fontsize=8, ncol=2)
    _finish_axes(axis)
    return save_figure(figure, output_path)


def plot_replicate_variation(results: pd.DataFrame, output_path: str | Path) -> Path:
    response = _column(results, ["pollination_success_percentage"])
    if "replicate_id" not in results:
        raise ValueError("Falta replicate_id")
    replicate_count = int(results["replicate_id"].nunique())
    if replicate_count < 2:
        raise ValueError("Se requieren al menos dos réplicas")
    figure, axis = plt.subplots(figsize=(7.8, 4.8), constrained_layout=True)
    group_keys = [name for name in ("sample_id", "layout") if name in results]
    if "sample_id" in group_keys:
        rows: list[dict[str, float]] = []
        ordered = results.sort_values("replicate_id")
        for count in range(2, replicate_count + 1):
            subset = ordered[ordered["replicate_id"] < count]
            standard_errors = (
                subset.groupby(group_keys, dropna=False)[response].std(ddof=1)
                / np.sqrt(count)
            ).dropna()
            if standard_errors.empty:
                continue
            rows.append(
                {
                    "replicates": float(count),
                    "median": float(standard_errors.median()),
                    "q1": float(standard_errors.quantile(0.25)),
                    "q3": float(standard_errors.quantile(0.75)),
                }
            )
        convergence = pd.DataFrame(rows)
        if convergence.empty:
            raise ValueError("No se pudo estimar variación entre réplicas")
        axis.errorbar(
            convergence["replicates"],
            convergence["median"],
            yerr=np.vstack(
                (
                    convergence["median"] - convergence["q1"],
                    convergence["q3"] - convergence["median"],
                )
            ),
            color=MALE_COLOR,
            marker="o",
            capsize=4,
        )
        axis.set(
            xlabel="Número acumulado de réplicas",
            ylabel="Error estándar entre réplicas (puntos porcentuales)",
        )
        axis.set_title("Precisión al aumentar réplicas (mediana e IQR)")
        axis.set_xticks(convergence["replicates"].astype(int))
    else:
        grouped = results.groupby("replicate_id")[response].agg(["mean", "std", "count"])
        axis.errorbar(
            grouped.index,
            grouped["mean"],
            yerr=grouped["std"].fillna(0),
            color=MALE_COLOR,
            marker="o",
            capsize=3,
        )
        axis.set(
            xlabel="Identificador de réplica",
            ylabel="Flores adecuadamente polinizadas (%)",
        )
        axis.set_title("Variación estocástica entre réplicas (media ± DE)")
    _finish_axes(axis)
    return save_figure(figure, output_path)


def plot_time_series(history: pd.DataFrame | Sequence[Mapping[str, Any]], output_path: str | Path, *, metric: str) -> Path:
    frame = pd.DataFrame(history)
    tick = _column(frame, ["tick", "time", "step"])
    if metric not in frame:
        raise ValueError(f"Falta la métrica temporal {metric!r}")
    ylabel = "Flores adecuadamente polinizadas (%)" if "percentage" in metric else "Polen medio (unidades relativas)"
    figure, axis = plt.subplots(figsize=(8.0, 4.6), constrained_layout=True)
    axis.plot(frame[tick], frame[metric], color=MALE_COLOR, linewidth=1.7)
    axis.set(xlabel="Tiempo (ticks)", ylabel=ylabel)
    axis.set_title("Evolución temporal de la polinización" if "percentage" in metric else "Evolución temporal del polen recibido")
    _finish_axes(axis)
    return save_figure(figure, output_path)


def plot_pollen_histogram(values: Iterable[float], output_path: str | Path) -> Path:
    pollen = np.asarray(list(values), dtype=float)
    pollen = pollen[np.isfinite(pollen)]
    if pollen.size == 0:
        raise ValueError("No hay valores de polen para graficar")
    # ``bins='auto'`` can request millions of bins for nearly degenerate values
    # with one distant outlier.  A bounded square-root rule is stable and legible.
    bins = min(40, max(5, int(np.ceil(np.sqrt(pollen.size)))))
    figure, axis = plt.subplots(figsize=(7.7, 4.7), constrained_layout=True)
    axis.hist(pollen, bins=bins, facecolor="white", edgecolor=FEMALE_COLOR, hatch="//")
    axis.set(xlabel="Polen recibido (unidades relativas)", ylabel="Número de flores femeninas")
    axis.set_title("Distribución final del polen recibido")
    _finish_axes(axis, grid=False)
    return save_figure(figure, output_path)


def plot_pollen_map(
    flowers: Iterable[Any],
    output_path: str | Path,
    *,
    title: str = "Distribución espacial final del polen",
) -> Path:
    records = []
    for flower in flowers:
        sex = getattr(flower, "sex", None)
        sex_value = getattr(sex, "value", sex)
        x = getattr(flower, "x", None)
        y = getattr(flower, "y", None)
        position = getattr(flower, "position", getattr(flower, "pos", None))
        if position is not None and (x is None or y is None):
            x, y = position
        records.append({"x": x, "y": y, "sex": str(sex_value).lower(), "pollen": getattr(flower, "pollen_received", 0.0)})
    frame = pd.DataFrame(records).dropna(subset=["x", "y"])
    if frame.empty:
        raise ValueError("No se encontraron posiciones florales")
    female = frame[frame["sex"].str.contains("female|femen")]
    male = frame[~frame.index.isin(female.index)]
    figure, axis = plt.subplots(figsize=(7.0, 6.0), constrained_layout=True)
    if not male.empty:
        axis.scatter(male["x"], male["y"], marker="^", c="lightgray", edgecolor=NEUTRAL_COLOR, s=22, label="Masculina")
    scatter = axis.scatter(female["x"], female["y"], marker="o", c=female["pollen"], cmap="cividis", edgecolor=NEUTRAL_COLOR, linewidth=0.3, s=25, label="Femenina")
    colorbar = figure.colorbar(scatter, ax=axis)
    colorbar.set_label("Polen recibido (unidades relativas)")
    axis.set(xlabel="Posición X (celdas)", ylabel="Posición Y (celdas)")
    axis.set_title(title)
    axis.set_aspect("equal")
    axis.legend(frameon=False)
    return save_figure(figure, output_path)


def generate_conceptual_figures(output_dir: str | Path) -> list[Path]:
    """Generate only conceptual figures, which do not imply simulated results."""

    directory = Path(output_dir)
    return [
        plot_model_architecture(directory / "arquitectura_modelo.png"),
        plot_flower_states(directory / "estados_flor.png"),
        plot_bee_states(directory / "estados_abeja.png"),
        plot_model_logic(directory / "logica_modelo.png"),
        plot_pollen_transfer(directory / "transferencia_polen.png"),
        plot_layout_schematics(directory / "layouts_cultivo.png"),
    ]
