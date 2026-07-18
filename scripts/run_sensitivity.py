"""Run LHS/PRCC and the bee-count × female-proportion interaction experiment."""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.run_batch import (  # noqa: E402
    build_run_payloads,
    execute_payloads,
    load_parameter_ranges,
    run_batch_experiment,
    write_batch_outputs,
)
from src.run_single import load_config_mapping  # noqa: E402

LOGGER = logging.getLogger(__name__)


def run_interaction_experiment(
    base_config: Mapping[str, Any],
    *,
    layouts: Sequence[str] = ("strip",),
    replicates: int = 3,
    master_seed: int = 12026,
    workers: int | str = 1,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Execute the full 12 × 11 factorial grid requested as a complement to PRCC."""

    records = []
    sample_id = 0
    for n_bees in range(5, 61, 5):
        for female_proportion in np.round(np.arange(0.30, 0.801, 0.05), 2):
            records.append(
                {
                    "sample_id": sample_id,
                    "n_bees": n_bees,
                    "female_proportion": float(female_proportion),
                }
            )
            sample_id += 1
    design = pd.DataFrame.from_records(records)
    payloads = build_run_payloads(
        base_config,
        design,
        layouts=layouts,
        replicates=replicates,
        master_seed=master_seed,
    )
    return execute_payloads(payloads, workers)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config/base_config.yaml")
    parser.add_argument("--ranges", default="config/parameter_ranges.yaml")
    parser.add_argument("--samples", type=int, default=500)
    parser.add_argument("--replicates", type=int, default=1)
    parser.add_argument("--layout", action="append", choices=("uniform", "checkerboard", "strip", "cluster"))
    parser.add_argument("--workers", default="auto")
    parser.add_argument("--master-seed", type=int, default=2026)
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    parser.add_argument("--interaction-replicates", type=int, default=3)
    parser.add_argument("--skip-interaction", action="store_true", help="Omite el factorial adicional de 396 ejecuciones por layout")
    parser.add_argument("--log-level", default="INFO", choices=("DEBUG", "INFO", "WARNING", "ERROR"))
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=getattr(logging, args.log_level), format="%(levelname)s: %(message)s")
    layouts = args.layout or ["strip"]
    base_config = load_config_mapping(args.config)
    LOGGER.info(
        "Sensibilidad: %d × %d × %d = %d ejecuciones",
        args.samples,
        args.replicates,
        len(layouts),
        args.samples * args.replicates * len(layouts),
    )
    outputs = run_batch_experiment(
        base_config,
        load_parameter_ranges(args.ranges),
        n_samples=args.samples,
        replicates=args.replicates,
        layouts=layouts,
        master_seed=args.master_seed,
        workers=args.workers,
    )
    write_batch_outputs(args.output_dir, *outputs)
    if not args.skip_interaction:
        LOGGER.info(
            "Interacción: 132 combinaciones × %d réplicas × %d layouts = %d ejecuciones",
            args.interaction_replicates,
            len(layouts),
            132 * args.interaction_replicates * len(layouts),
        )
        interaction, failures = run_interaction_experiment(
            base_config,
            layouts=layouts,
            replicates=args.interaction_replicates,
            master_seed=args.master_seed + 10_000,
            workers=args.workers,
        )
        args.output_dir.mkdir(parents=True, exist_ok=True)
        interaction.to_csv(args.output_dir / "interaction_bees_female_ratio.csv", index=False)
        if not failures.empty:
            failure_path = args.output_dir / "failed_runs.csv"
            existing = pd.read_csv(failure_path) if failure_path.is_file() else pd.DataFrame()
            pd.concat([existing, failures], ignore_index=True).to_csv(failure_path, index=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

