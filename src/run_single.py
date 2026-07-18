"""Run one reproducible pollination simulation from YAML configuration."""

from __future__ import annotations

import argparse
import dataclasses
import json
import logging
from collections.abc import Mapping, Sequence
from enum import Enum
from pathlib import Path
from typing import Any

import numpy as np
import yaml

LOGGER = logging.getLogger(__name__)


def load_config_mapping(path: str | Path) -> dict[str, Any]:
    """Load a plain model configuration without binding the CLI to one config class."""

    config_path = Path(path)
    if not config_path.is_file():
        raise FileNotFoundError(f"No existe el archivo de configuración: {config_path}")
    with config_path.open("r", encoding="utf-8") as stream:
        loaded = yaml.safe_load(stream)
    if not isinstance(loaded, Mapping):
        raise ValueError("La configuración YAML debe ser un mapeo")
    config = dict(loaded)
    # Accept a convenient top-level `model:` section while keeping flat YAML valid.
    if isinstance(config.get("model"), Mapping):
        model_section = dict(config.pop("model"))
        model_section.update(config)
        config = model_section
    return config


def _plain_value(value: Any) -> Any:
    """Convert dataclasses, enums and NumPy scalars into serialisable Python values."""

    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {key: _plain_value(item) for key, item in dataclasses.asdict(value).items()}
    if isinstance(value, Mapping):
        return {str(key): _plain_value(item) for key, item in value.items()}
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, (list, tuple)):
        return [_plain_value(item) for item in value]
    return value


def _config_object(config: Mapping[str, Any]) -> Any:
    """Use the core's validated config object when it exposes a supported factory."""

    try:
        from .config import ModelConfig  # type: ignore[attr-defined]
    except (ImportError, AttributeError):
        return dict(config)
    for factory_name in ("from_dict", "from_mapping"):
        factory = getattr(ModelConfig, factory_name, None)
        if callable(factory):
            return factory(dict(config))
    try:
        return ModelConfig(**dict(config))
    except TypeError:
        # Some cores validate a mapping in __init__ rather than keyword arguments.
        return ModelConfig(dict(config))


def _construct_model(config: Mapping[str, Any]) -> Any:
    try:
        from .model import PollinationModel
    except ImportError as exc:
        raise RuntimeError("No se pudo importar src.model.PollinationModel") from exc

    validated = _config_object(config)
    try:
        return PollinationModel(validated)
    except TypeError as positional_error:
        try:
            return PollinationModel(config=validated)
        except TypeError:
            try:
                return PollinationModel(**dict(config))
            except TypeError:
                raise positional_error


create_model = _construct_model


def _extract_summary(model: Any, run_result: Any) -> dict[str, Any]:
    """Extract final metrics from the core while accepting small API variations."""

    candidates = [
        run_result,
        getattr(model, "summary", None),
        getattr(model, "results", None),
        getattr(model, "final_metrics", None),
    ]
    for method_name in ("get_summary", "get_final_metrics", "collect_final_metrics"):
        method = getattr(model, method_name, None)
        if callable(method):
            candidates.append(method())
    for candidate in candidates:
        if dataclasses.is_dataclass(candidate) and not isinstance(candidate, type):
            return dict(_plain_value(candidate))
        if isinstance(candidate, Mapping):
            return dict(_plain_value(candidate))

    metrics_history = getattr(model, "metrics_history", None)
    if isinstance(metrics_history, Sequence) and metrics_history:
        latest = metrics_history[-1]
        if isinstance(latest, Mapping):
            return dict(_plain_value(latest))
    raise RuntimeError("El modelo terminó sin exponer un resumen de métricas")


def _normalise_primary_metric(summary: dict[str, Any]) -> dict[str, Any]:
    """Guarantee the canonical percentage name used by the PRCC workflow."""

    if "pollination_success_percentage" in summary:
        return summary
    for key in ("pollination_percentage", "success_percentage"):
        if key in summary:
            summary["pollination_success_percentage"] = float(summary[key])
            return summary
    if "pollination_success" in summary:
        value = float(summary["pollination_success"])
        summary["pollination_success_percentage"] = 100.0 * value if value <= 1 else value
        return summary
    raise RuntimeError("El resumen no contiene pollination_success_percentage")


def execute_model(model: Any, config: Mapping[str, Any]) -> dict[str, Any]:
    """Execute an already-created model and return its canonical final summary."""

    run_method = getattr(model, "run", None)
    if callable(run_method):
        run_result = run_method()
    else:
        step = getattr(model, "step", None)
        if not callable(step):
            raise RuntimeError("PollinationModel debe implementar run() o step()")
        ticks = int(config.get("simulation_ticks", config.get("ticks", 0)))
        if ticks <= 0:
            raise ValueError("simulation_ticks debe ser mayor que cero")
        for _ in range(ticks):
            step()
        run_result = None
    summary = _normalise_primary_metric(_extract_summary(model, run_result))
    summary.setdefault("seed", config.get("seed"))
    summary.setdefault("layout", config.get("layout"))
    return summary


def run_model(config: Mapping[str, Any]) -> tuple[Any, dict[str, Any]]:
    """Execute one model and return both its object and canonical final summary."""

    model = create_model(config)
    return model, execute_model(model, config)


def run_simulation(config: Mapping[str, Any]) -> dict[str, Any]:
    """Construct, execute and summarise one model using only serialisable input."""

    return run_model(config)[1]


def _parse_override(text: str) -> tuple[str, Any]:
    if "=" not in text:
        raise argparse.ArgumentTypeError("Los cambios deben usar NOMBRE=VALOR")
    name, raw_value = text.split("=", 1)
    if not name:
        raise argparse.ArgumentTypeError("El nombre del parámetro no puede estar vacío")
    return name, yaml.safe_load(raw_value)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config/base_config.yaml")
    parser.add_argument("--layout", choices=("uniform", "checkerboard", "strip", "cluster"))
    parser.add_argument("--seed", type=int)
    parser.add_argument("--set", dest="overrides", action="append", default=[], type=_parse_override)
    parser.add_argument("--output", type=Path, help="Ruta JSON opcional para el resumen")
    parser.add_argument("--log-level", default="INFO", choices=("DEBUG", "INFO", "WARNING", "ERROR"))
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=getattr(logging, args.log_level), format="%(levelname)s: %(message)s")
    config = load_config_mapping(args.config)
    config.update(dict(args.overrides))
    if args.layout is not None:
        config["layout"] = args.layout
    if args.seed is not None:
        if args.seed < 0:
            raise ValueError("seed debe ser no negativa")
        config["seed"] = args.seed
    summary = run_simulation(config)
    encoded = json.dumps(_plain_value(summary), ensure_ascii=False, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded + "\n", encoding="utf-8")
        LOGGER.info("Resumen guardado en %s", args.output)
    print(encoded)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
