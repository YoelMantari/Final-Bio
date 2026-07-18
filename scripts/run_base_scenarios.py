"""Execute the four spatial layouts with the pedagogical base configuration."""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.run_single import create_model, execute_model, load_config_mapping  # noqa: E402
from src.visualization import (  # noqa: E402
    plot_layout_comparison,
    plot_pollen_histogram,
    plot_pollen_map,
    plot_time_series,
)

LOGGER = logging.getLogger(__name__)
LAYOUTS = ("uniform", "checkerboard", "strip", "cluster")


def _flowers(model: Any) -> list[Any]:
    for owner in (model, getattr(model, "environment", None), getattr(model, "grid", None)):
        if owner is None:
            continue
        collection = getattr(owner, "flowers", None)
        if isinstance(collection, Mapping):
            return list(collection.values())
        if isinstance(collection, Iterable) and not isinstance(collection, (str, bytes)):
            return list(collection)
    return []


def _history(model: Any) -> pd.DataFrame:
    for name in ("metrics_history", "history", "time_series", "model_history"):
        value = getattr(model, name, None)
        if isinstance(value, pd.DataFrame):
            return value.copy()
        if isinstance(value, Sequence) and value and isinstance(value[0], Mapping):
            return pd.DataFrame(value)
    method = getattr(model, "get_metrics", None)
    if callable(method):
        value = method()
        if isinstance(value, pd.DataFrame):
            return value.copy()
        if isinstance(value, Sequence) and value and isinstance(value[0], Mapping):
            return pd.DataFrame(value)
    return pd.DataFrame()


def _female_pollen(flowers: Iterable[Any]) -> list[float]:
    values = []
    for flower in flowers:
        sex = getattr(flower, "sex", "")
        sex = str(getattr(sex, "value", sex)).lower()
        if "female" in sex or "femen" in sex:
            values.append(float(getattr(flower, "pollen_received", 0.0)))
    return values


def _plot_run_details(model: Any, layout: str, figures_dir: Path) -> None:
    flowers = _flowers(model)
    if flowers:
        try:
            plot_pollen_map(flowers, figures_dir / f"base_{layout}_final.png", title=f"Estado final: diseño {layout}")
            pollen = _female_pollen(flowers)
            if pollen:
                plot_pollen_histogram(pollen, figures_dir / f"base_{layout}_pollen_histogram.png")
        except (TypeError, ValueError) as exc:
            LOGGER.warning("No se pudo graficar el estado %s: %s", layout, exc)
    history = _history(model)
    if history.empty:
        return
    if "pollination_success" in history and "pollination_success_percentage" not in history:
        values = pd.to_numeric(history["pollination_success"], errors="coerce")
        history["pollination_success_percentage"] = np.where(values <= 1, values * 100, values)
    for metric, suffix in (
        ("pollination_success_percentage", "pollination_time"),
        ("mean_pollen_received", "mean_pollen_time"),
    ):
        if metric in history:
            try:
                plot_time_series(history, figures_dir / f"base_{layout}_{suffix}.png", metric=metric)
            except ValueError as exc:
                LOGGER.warning("No se pudo graficar %s para %s: %s", metric, layout, exc)


def run_base_scenarios(
    config: Mapping[str, Any],
    *,
    replicates: int = 1,
    master_seed: int = 2026,
    figures_dir: str | Path = "figures",
    paired_seeds: bool = True,
) -> pd.DataFrame:
    if replicates < 1:
        raise ValueError("replicates debe ser al menos uno")
    sequence_count = replicates if paired_seeds else len(LAYOUTS) * replicates
    sequences = np.random.SeedSequence(master_seed).spawn(sequence_count)
    paired_run_seeds = [
        int(sequence.generate_state(1, dtype=np.uint32)[0]) for sequence in sequences
    ]
    records: list[dict[str, Any]] = []
    sequence_index = 0
    for layout in LAYOUTS:
        for replicate_id in range(replicates):
            run_config = dict(config)
            if paired_seeds:
                run_seed = paired_run_seeds[replicate_id]
            else:
                run_seed = paired_run_seeds[sequence_index]
                sequence_index += 1
            run_config.update({"layout": layout, "seed": run_seed})
            LOGGER.info("Escenario %s, réplica %d, semilla %d", layout, replicate_id, run_seed)
            model = create_model(run_config)
            if replicate_id == 0:
                initial_flowers = _flowers(model)
                if initial_flowers:
                    try:
                        plot_pollen_map(
                            initial_flowers,
                            Path(figures_dir) / f"base_{layout}_initial.png",
                            title=f"Estado inicial: diseño {layout}",
                        )
                    except (TypeError, ValueError) as exc:
                        LOGGER.warning("No se pudo graficar el estado inicial %s: %s", layout, exc)
            summary = execute_model(model, run_config)
            records.append(
                {
                    "master_seed": master_seed,
                    "layout": layout,
                    "replicate_id": replicate_id,
                    "seed_block": replicate_id if paired_seeds else sequence_index - 1,
                    "run_seed": run_seed,
                    **summary,
                }
            )
            if replicate_id == 0:
                _plot_run_details(model, layout, Path(figures_dir))
    return pd.DataFrame.from_records(records)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config/base_config.yaml")
    parser.add_argument("--replicates", type=int, default=1)
    parser.add_argument("--master-seed", type=int, default=2026)
    parser.add_argument("--output", type=Path, default=Path("data/base_scenarios.csv"))
    parser.add_argument("--figures-dir", type=Path, default=Path("figures"))
    parser.add_argument(
        "--independent-layout-seeds",
        action="store_true",
        help="Usa semillas distintas por diseño; por defecto las semillas se bloquean por réplica.",
    )
    parser.add_argument("--log-level", default="INFO", choices=("DEBUG", "INFO", "WARNING", "ERROR"))
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=getattr(logging, args.log_level), format="%(levelname)s: %(message)s")
    results = run_base_scenarios(
        load_config_mapping(args.config),
        replicates=args.replicates,
        master_seed=args.master_seed,
        figures_dir=args.figures_dir,
        paired_seeds=not args.independent_layout_seeds,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(args.output, index=False)
    plot_layout_comparison(results, args.figures_dir / "layout_comparison.png")
    LOGGER.info("Resultados reales guardados en %s", args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
