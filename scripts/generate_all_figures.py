"""Generate conceptual figures and data-backed result figures without fabrication."""

from __future__ import annotations

import argparse
import logging
import shutil
import sys
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.lhs_sampling import DEFAULT_PARAMETER_RANGES  # noqa: E402
from src.reporting import generate_results_tables  # noqa: E402
from src.visualization import (  # noqa: E402
    generate_conceptual_figures,
    plot_interaction_heatmap,
    plot_layout_comparison,
    plot_parameter_scatter_grid,
    plot_prcc_forest,
    plot_prcc_stability,
    plot_replicate_variation,
)

LOGGER = logging.getLogger(__name__)


def _copy(source: Path, *destinations: Path) -> None:
    for destination in destinations:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


def generate_all_figures(
    data_dir: str | Path = "data",
    figures_dir: str | Path = "figures",
    report_images_dir: str | Path = "report/images",
    *,
    layout: str | None = None,
) -> list[Path]:
    data_path, figure_path, report_path = Path(data_dir), Path(figures_dir), Path(report_images_dir)
    generated = generate_conceptual_figures(figure_path)
    aliases = {
        "arquitectura_modelo.png": ["paper_fig01_landscape.png"],
        "layouts_cultivo.png": ["paper_fig02_layouts.png"],
        "logica_modelo.png": ["paper_fig03_model_logic.png"],
        "transferencia_polen.png": ["paper_fig04_pollen_transfer.png"],
        "estados_flor.png": [],
        "estados_abeja.png": [],
    }
    for filename, extra_names in aliases.items():
        source = figure_path / filename
        destinations = [report_path / filename]
        for alias in extra_names:
            destinations.extend((figure_path / alias, report_path / alias))
        _copy(source, *destinations)

    prcc_path = data_path / "prcc_results.csv"
    if prcc_path.is_file():
        frame = pd.read_csv(prcc_path)
        if not frame.empty:
            if "layout" in frame:
                chosen = layout or str(frame["layout"].iloc[0])
                frame = frame[frame["layout"] == chosen]
            target = plot_prcc_forest(frame, figure_path / "prcc_resultados.png")
            generated.append(target)
            _copy(target, figure_path / "paper_fig07_prcc.png", report_path / "prcc_resultados.png", report_path / "paper_fig07_prcc.png")
    else:
        LOGGER.info("PRCC omitido: no existe %s", prcc_path)

    stability_path = data_path / "prcc_stability.csv"
    if stability_path.is_file():
        frame = pd.read_csv(stability_path)
        if not frame.empty:
            target = plot_prcc_stability(frame, figure_path / "prcc_stability.png")
            generated.append(target)
            _copy(
                target,
                figure_path / "paper_fig06_prcc_stability.png",
                report_path / "paper_fig06_prcc_stability.png",
            )

    aggregated_path = data_path / "aggregated_results.csv"
    if aggregated_path.is_file():
        frame = pd.read_csv(aggregated_path)
        if not frame.empty:
            if layout and "layout" in frame:
                frame = frame[frame["layout"] == layout]
            parameters = [name for name in DEFAULT_PARAMETER_RANGES if name in frame]
            if parameters and "pollination_success_percentage" in frame:
                generated.append(plot_parameter_scatter_grid(frame, parameters, figure_path / "parameter_scatter_grid.png"))

    interaction_path = data_path / "interaction_bees_female_ratio.csv"
    if interaction_path.is_file():
        frame = pd.read_csv(interaction_path)
        if layout and "layout" in frame:
            frame = frame[frame["layout"] == layout]
        if not frame.empty:
            target = plot_interaction_heatmap(frame, figure_path / "interaction_bees_female_ratio.png")
            generated.append(target)
            _copy(target, figure_path / "paper_fig08_bees_female_ratio.png", report_path / "paper_fig08_bees_female_ratio.png")

    base_path = data_path / "base_scenarios.csv"
    if base_path.is_file():
        frame = pd.read_csv(base_path)
        if not frame.empty:
            target = plot_layout_comparison(frame, figure_path / "layout_comparison.png")
            generated.append(target)
            _copy(target, figure_path / "paper_fig09_layout_comparison.png", report_path / "paper_fig09_layout_comparison.png")

    replicate_figure_created = False
    raw_path = data_path / "raw_results.csv"
    if raw_path.is_file():
        frame = pd.read_csv(raw_path)
        if not frame.empty and "replicate_id" in frame and frame["replicate_id"].nunique() > 1:
            target = plot_replicate_variation(frame, figure_path / "replicate_variation.png")
            generated.append(target)
            _copy(target, figure_path / "paper_fig05_replicates.png", report_path / "paper_fig05_replicates.png")
            replicate_figure_created = True

    # If an older one-replicate LHS file is present, the factorial experiment
    # still provides real repeated data for this diagnostic.
    if not replicate_figure_created and interaction_path.is_file():
        frame = pd.read_csv(interaction_path)
        if layout and "layout" in frame:
            frame = frame[frame["layout"] == layout]
        if not frame.empty and "replicate_id" in frame and frame["replicate_id"].nunique() > 1:
            target = plot_replicate_variation(frame, figure_path / "replicate_variation.png")
            generated.append(target)
            _copy(target, figure_path / "paper_fig05_replicates.png", report_path / "paper_fig05_replicates.png")

    # Base-run details are created by run_base_scenarios; expose stable report names.
    base_aliases = {
        "base_strip_initial.png": ["estado_inicial_base.png"],
        "base_strip_final.png": ["estado_final_base.png", "mapa_polen_final.png"],
        "base_strip_pollination_time.png": ["curva_temporal_flores_polinizadas.png"],
        "base_strip_mean_pollen_time.png": ["curva_temporal_polen_promedio.png"],
        "base_strip_pollen_histogram.png": ["histograma_polen_recibido.png"],
        "layout_comparison.png": ["comparacion_disenos.png"],
        "parameter_scatter_grid.png": [],
    }
    for source_name, alias_names in base_aliases.items():
        source = figure_path / source_name
        if not source.is_file():
            continue
        destinations = [report_path / source_name]
        for alias in alias_names:
            destinations.extend((figure_path / alias, report_path / alias))
        _copy(source, *destinations)

    generate_results_tables(data_path, ROOT / "report" / "tablas_generadas.tex")
    return generated


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--figures-dir", type=Path, default=Path("figures"))
    parser.add_argument("--report-images-dir", type=Path, default=Path("report/images"))
    parser.add_argument("--layout", choices=("uniform", "checkerboard", "strip", "cluster"))
    parser.add_argument("--log-level", default="INFO", choices=("DEBUG", "INFO", "WARNING", "ERROR"))
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=getattr(logging, args.log_level), format="%(levelname)s: %(message)s")
    generated = generate_all_figures(args.data_dir, args.figures_dir, args.report_images_dir, layout=args.layout)
    LOGGER.info("Se generaron %d figuras; las figuras de resultados sin CSV real fueron omitidas", len(generated))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
