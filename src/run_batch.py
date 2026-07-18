"""Sequential or process-parallel execution of LHS sensitivity experiments."""

from __future__ import annotations

import argparse
import logging
import math
import os
import traceback
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from scipy import stats

from .lhs_sampling import generate_lhs_samples, save_lhs_samples
from .prcc import calculate_prcc
from .run_single import load_config_mapping, run_simulation

LOGGER = logging.getLogger(__name__)
PRIMARY_OUTPUT = "pollination_success_percentage"
IDENTITY_COLUMNS = ["master_seed", "sample_id", "replicate_id", "run_seed", "layout"]


def load_parameter_ranges(path: str | Path) -> dict[str, Any]:
    """Load ranges from either a direct mapping or a ``parameters`` section."""

    range_path = Path(path)
    if not range_path.is_file():
        raise FileNotFoundError(f"No existe el archivo de rangos: {range_path}")
    with range_path.open("r", encoding="utf-8") as stream:
        loaded = yaml.safe_load(stream)
    if not isinstance(loaded, Mapping):
        raise ValueError("El archivo de rangos debe contener un mapeo")
    for key in ("parameters", "parameter_ranges", "ranges"):
        if isinstance(loaded.get(key), Mapping):
            return dict(loaded[key])
    return dict(loaded)


def resolve_workers(workers: int | str) -> int:
    """Resolve ``auto`` conservatively while validating explicit worker counts."""

    if isinstance(workers, str):
        if workers.lower() == "auto":
            return max(1, os.cpu_count() or 1)
        try:
            workers = int(workers)
        except ValueError as exc:
            raise ValueError("workers debe ser 'auto' o un entero positivo") from exc
    if isinstance(workers, bool) or workers < 1:
        raise ValueError("workers debe ser al menos uno")
    return int(workers)


def _execute_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Top-level worker: consume and return plain dictionaries for pickling."""

    metadata = dict(payload["metadata"])
    parameters = dict(payload["parameters"])
    config = dict(payload["base_config"])
    config.update(parameters)
    config["layout"] = metadata["layout"]
    config["seed"] = metadata["run_seed"]
    try:
        summary = run_simulation(config)
        record = {**metadata, **parameters, **summary}
        return {"ok": True, "record": record}
    except Exception as exc:  # noqa: BLE001 - one failed stochastic run must not abort a batch
        return {
            "ok": False,
            "record": {
                **metadata,
                **parameters,
                "error_type": type(exc).__name__,
                "error_message": str(exc),
                "traceback": traceback.format_exc(),
            },
        }


def build_run_payloads(
    base_config: Mapping[str, Any],
    samples: pd.DataFrame,
    *,
    layouts: Sequence[str],
    replicates: int,
    master_seed: int,
) -> list[dict[str, Any]]:
    """Create deterministic independent runs using :class:`SeedSequence`."""

    if replicates < 1:
        raise ValueError("replicates debe ser al menos uno")
    if not layouts:
        raise ValueError("Debe seleccionarse al menos un layout")
    allowed = {"uniform", "checkerboard", "strip", "cluster"}
    unknown = set(layouts) - allowed
    if unknown:
        raise ValueError(f"Layouts desconocidos: {sorted(unknown)}")
    if master_seed < 0:
        raise ValueError("master_seed debe ser no negativa")
    if "sample_id" not in samples:
        raise ValueError("La tabla LHS debe contener sample_id")

    count = len(samples) * len(layouts) * replicates
    child_sequences = np.random.SeedSequence(master_seed).spawn(count)
    parameter_names = [column for column in samples.columns if column != "sample_id"]
    payloads: list[dict[str, Any]] = []
    sequence_index = 0
    for layout in layouts:
        for row in samples.itertuples(index=False):
            row_dict = row._asdict()
            sample_id = int(row_dict.pop("sample_id"))
            parameters = {
                name: row_dict[name].item() if isinstance(row_dict[name], np.generic) else row_dict[name]
                for name in parameter_names
            }
            for replicate_id in range(replicates):
                run_seed = int(child_sequences[sequence_index].generate_state(1, dtype=np.uint32)[0])
                sequence_index += 1
                payloads.append(
                    {
                        "base_config": dict(base_config),
                        "parameters": parameters,
                        "metadata": {
                            "master_seed": int(master_seed),
                            "sample_id": sample_id,
                            "replicate_id": replicate_id,
                            "run_seed": run_seed,
                            "layout": layout,
                        },
                    }
                )
    return payloads


def execute_payloads(
    payloads: Sequence[dict[str, Any]], workers: int | str = 1
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Execute runs without allowing a single model error to stop the experiment."""

    worker_count = resolve_workers(workers)
    LOGGER.info("Ejecutando %d simulaciones con %d trabajador(es)", len(payloads), worker_count)
    if worker_count == 1:
        outcomes = map(_execute_payload, payloads)
    else:
        with ProcessPoolExecutor(max_workers=worker_count) as executor:
            outcomes = executor.map(_execute_payload, payloads, chunksize=1)
            outcomes = list(outcomes)

    successful: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    for outcome in outcomes:
        (successful if outcome["ok"] else failed).append(outcome["record"])
    return pd.DataFrame(successful), pd.DataFrame(failed)


def _numeric_output_columns(raw: pd.DataFrame, parameter_names: Sequence[str]) -> list[str]:
    excluded = set(IDENTITY_COLUMNS) | set(parameter_names) | {"seed"}
    return [
        column
        for column in raw.select_dtypes(include=[np.number]).columns
        if column not in excluded
    ]


def aggregate_replicates(
    raw_results: pd.DataFrame,
    parameter_names: Sequence[str],
    *,
    confidence: float = 0.95,
) -> pd.DataFrame:
    """Aggregate repeated runs by sample and layout, retaining LHS coordinates."""

    if raw_results.empty:
        return pd.DataFrame()
    if not 0 < confidence < 1:
        raise ValueError("confidence debe estar entre cero y uno")
    outputs = _numeric_output_columns(raw_results, parameter_names)
    group_columns = ["sample_id", "layout"]
    records: list[dict[str, Any]] = []
    critical = float(stats.norm.ppf((1 + confidence) / 2))
    for keys, group in raw_results.groupby(group_columns, sort=True, dropna=False):
        record: dict[str, Any] = {"sample_id": keys[0], "layout": keys[1]}
        record["n_replicates"] = len(group)
        for name in parameter_names:
            record[name] = group[name].iloc[0]
        for output in outputs:
            values = pd.to_numeric(group[output], errors="coerce").dropna()
            if values.empty:
                continue
            mean = float(values.mean())
            median = float(values.median())
            std = float(values.std(ddof=1)) if len(values) > 1 else 0.0
            half_width = critical * std / math.sqrt(len(values)) if len(values) > 1 else 0.0
            record[f"{output}_mean"] = mean
            record[f"{output}_median"] = median
            record[f"{output}_std"] = std
            record[f"{output}_cv"] = std / abs(mean) if mean != 0 else np.nan
            record[f"{output}_ci_lower"] = mean - half_width
            record[f"{output}_ci_upper"] = mean + half_width
            # The unsuffixed metric is the replicate mean used by PRCC.
            record[output] = mean
        records.append(record)
    return pd.DataFrame.from_records(records)


def run_batch_experiment(
    base_config: Mapping[str, Any],
    parameter_ranges: Mapping[str, Any] | None = None,
    *,
    n_samples: int = 500,
    replicates: int = 1,
    layouts: Sequence[str] = ("strip",),
    master_seed: int = 2026,
    workers: int | str = 1,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Generate LHS, run simulations, aggregate replicates and calculate PRCC."""

    samples = generate_lhs_samples(n_samples, parameter_ranges, seed=master_seed)
    payloads = build_run_payloads(
        base_config,
        samples,
        layouts=layouts,
        replicates=replicates,
        master_seed=master_seed,
    )
    raw, failed = execute_payloads(payloads, workers)
    parameter_names = [column for column in samples if column != "sample_id"]
    aggregated = aggregate_replicates(raw, parameter_names)
    prcc_frames: list[pd.DataFrame] = []
    if not aggregated.empty and PRIMARY_OUTPUT in aggregated:
        for layout, group in aggregated.groupby("layout", sort=False):
            if len(group) <= len(parameter_names) + 2:
                LOGGER.warning("No hay observaciones suficientes para PRCC en %s", layout)
                continue
            result = calculate_prcc(group[parameter_names], group[PRIMARY_OUTPUT])
            result.insert(0, "layout", layout)
            prcc_frames.append(result)
    prcc = pd.concat(prcc_frames, ignore_index=True) if prcc_frames else pd.DataFrame()
    return samples, raw, aggregated, failed, prcc


def write_batch_outputs(
    output_dir: str | Path,
    samples: pd.DataFrame,
    raw: pd.DataFrame,
    aggregated: pd.DataFrame,
    failed: pd.DataFrame,
    prcc: pd.DataFrame,
) -> None:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    save_lhs_samples(samples, directory / "lhs_samples.csv")
    parameter_names = [column for column in samples if column != "sample_id"]
    if raw.empty and not len(raw.columns):
        raw = pd.DataFrame(columns=IDENTITY_COLUMNS + parameter_names + [PRIMARY_OUTPUT])
    if aggregated.empty and not len(aggregated.columns):
        aggregated = pd.DataFrame(
            columns=["sample_id", "layout", "n_replicates", *parameter_names, PRIMARY_OUTPUT]
        )
    if prcc.empty and not len(prcc.columns):
        prcc = pd.DataFrame(
            columns=[
                "layout",
                "parameter",
                "prcc",
                "abs_prcc",
                "sign",
                "t_statistic",
                "degrees_of_freedom",
                "p_value",
                "p_value_adjusted",
                "ci_lower",
                "ci_upper",
                "ci_method",
                "significant",
                "n_observations",
            ]
        )
    raw.to_csv(directory / "raw_results.csv", index=False)
    aggregated.to_csv(directory / "aggregated_results.csv", index=False)
    prcc.to_csv(directory / "prcc_results.csv", index=False)
    if failed.empty:
        failed = pd.DataFrame(columns=IDENTITY_COLUMNS + ["error_type", "error_message", "traceback"])
    failed.to_csv(directory / "failed_runs.csv", index=False)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config/base_config.yaml")
    parser.add_argument("--ranges", default="config/parameter_ranges.yaml")
    parser.add_argument("--samples", type=int, default=500)
    parser.add_argument("--replicates", type=int, default=1)
    parser.add_argument(
        "--layout",
        action="append",
        choices=("uniform", "checkerboard", "strip", "cluster"),
        help="Puede repetirse; por defecto se usa strip",
    )
    parser.add_argument("--workers", default="1")
    parser.add_argument("--master-seed", type=int, default=2026)
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    parser.add_argument("--log-level", default="INFO", choices=("DEBUG", "INFO", "WARNING", "ERROR"))
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=getattr(logging, args.log_level), format="%(levelname)s: %(message)s")
    layouts = args.layout or ["strip"]
    LOGGER.info(
        "Diseño: %d muestras × %d réplicas × %d layouts = %d ejecuciones",
        args.samples,
        args.replicates,
        len(layouts),
        args.samples * args.replicates * len(layouts),
    )
    outputs = run_batch_experiment(
        load_config_mapping(args.config),
        load_parameter_ranges(args.ranges),
        n_samples=args.samples,
        replicates=args.replicates,
        layouts=layouts,
        master_seed=args.master_seed,
        workers=args.workers,
    )
    write_batch_outputs(args.output_dir, *outputs)
    LOGGER.info("Resultados guardados en %s", args.output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
