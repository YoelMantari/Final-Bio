"""Carga y validación estricta de archivos de configuración YAML."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml

from .layouts import LAYOUT_NAMES


class ConfigError(ValueError):
    """Error legible producido por una configuración inválida."""


REQUIRED_KEYS = {
    "grid_width",
    "grid_height",
    "total_flowers",
    "female_proportion",
    "n_bees",
    "layout",
    "simulation_ticks",
    "bloom_mean_male",
    "bloom_mean_female",
    "bloom_std_male",
    "bloom_std_female",
    "open_duration_male",
    "receptive_duration_female",
    "initial_pollen_male",
    "pollen_removal_fraction",
    "pollen_deposition_fraction",
    "grooming_fraction",
    "prob_move_base",
    "p_switch_male_to_female",
    "p_switch_female_to_male",
    "dissatisfaction_threshold",
    "pollination_threshold",
    "flowers_examined_per_tick",
    "seed",
}

DEFAULTS: dict[str, Any] = {
    "open_duration_female": None,
    "dissatisfaction_factor": 0.5,
    "preference_weight": 2.0,
    "movement_strategy": "resource_weighted",
    "toroidal": False,
}


def _number(config: Mapping[str, Any], key: str) -> float:
    value = config[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{key} debe ser numérico")
    return float(value)


def validate_config(config: Mapping[str, Any]) -> dict[str, Any]:
    """Valida el escenario y devuelve una copia normalizada e independiente."""

    if not isinstance(config, Mapping):
        raise ConfigError("La configuración debe ser un mapeo")
    normalized = deepcopy(dict(config))
    missing = sorted(REQUIRED_KEYS - normalized.keys())
    if missing:
        raise ConfigError(f"Faltan parámetros obligatorios: {', '.join(missing)}")
    for key, value in DEFAULTS.items():
        normalized.setdefault(key, value)
    if normalized["open_duration_female"] is None:
        normalized["open_duration_female"] = normalized["receptive_duration_female"]
    if "p_switch_preference" in normalized:
        shared_switch_probability = _number(normalized, "p_switch_preference")
        if not 0 <= shared_switch_probability <= 1:
            raise ConfigError("p_switch_preference debe pertenecer a [0, 1]")
        normalized["p_switch_male_to_female"] = shared_switch_probability
        normalized["p_switch_female_to_male"] = shared_switch_probability

    integer_nonnegative = ("total_flowers", "n_bees", "bloom_mean_male", "bloom_mean_female")
    integer_positive = (
        "grid_width",
        "grid_height",
        "simulation_ticks",
        "open_duration_male",
        "open_duration_female",
        "receptive_duration_female",
        "dissatisfaction_threshold",
        "flowers_examined_per_tick",
    )
    for key in integer_nonnegative + integer_positive + ("seed",):
        value = normalized[key]
        if isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError(f"{key} debe ser entero")
    for key in integer_nonnegative + ("seed",):
        if normalized[key] < 0:
            raise ConfigError(f"{key} debe ser no negativo")
    for key in integer_positive:
        if normalized[key] <= 0:
            raise ConfigError(f"{key} debe ser positivo")

    for key in ("bloom_std_male", "bloom_std_female", "initial_pollen_male"):
        if _number(normalized, key) < 0:
            raise ConfigError(f"{key} debe ser no negativo")
    if _number(normalized, "pollination_threshold") <= 0:
        raise ConfigError("pollination_threshold debe ser positivo")
    probability_keys = (
        "female_proportion",
        "pollen_removal_fraction",
        "pollen_deposition_fraction",
        "grooming_fraction",
        "prob_move_base",
        "p_switch_male_to_female",
        "p_switch_female_to_male",
        "dissatisfaction_factor",
    )
    for key in probability_keys:
        if not 0 <= _number(normalized, key) <= 1:
            raise ConfigError(f"{key} debe pertenecer a [0, 1]")
    if _number(normalized, "preference_weight") <= 0:
        raise ConfigError("preference_weight debe ser positivo")
    if normalized["layout"] not in LAYOUT_NAMES:
        raise ConfigError(f"layout debe ser uno de: {', '.join(LAYOUT_NAMES)}")
    if normalized["movement_strategy"] not in {"uniform", "resource_weighted"}:
        raise ConfigError("movement_strategy debe ser uniform o resource_weighted")
    if not isinstance(normalized["toroidal"], bool):
        raise ConfigError("toroidal debe ser booleano")
    return normalized


def load_config(
    path: str | Path,
    overrides: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Carga YAML, aplica sobrescrituras planas y valida el resultado."""

    config_path = Path(path)
    if not config_path.is_file():
        raise FileNotFoundError(f"No existe el archivo de configuración: {config_path}")
    with config_path.open("r", encoding="utf-8") as stream:
        data = yaml.safe_load(stream)
    if not isinstance(data, Mapping):
        raise ConfigError("El YAML debe contener un mapeo en su nivel superior")
    merged = dict(data)
    if overrides:
        merged.update(dict(overrides))
    return validate_config(merged)


def load_parameter_ranges(path: str | Path) -> dict[str, Any]:
    """Carga y valida la estructura básica de los rangos LHS."""

    range_path = Path(path)
    if not range_path.is_file():
        raise FileNotFoundError(f"No existe el archivo de rangos: {range_path}")
    with range_path.open("r", encoding="utf-8") as stream:
        data = yaml.safe_load(stream)
    if not isinstance(data, dict) or not isinstance(data.get("parameters"), dict):
        raise ConfigError("El archivo de rangos requiere una sección parameters")
    for name, specification in data["parameters"].items():
        if not isinstance(specification, dict):
            raise ConfigError(f"El rango de {name} debe ser un mapeo")
        if not {"min", "max", "type"} <= specification.keys():
            raise ConfigError(f"El rango de {name} requiere min, max y type")
        if specification["min"] >= specification["max"]:
            raise ConfigError(f"El mínimo de {name} debe ser menor que su máximo")
        if specification["type"] not in {"int", "float"}:
            raise ConfigError(f"El tipo de {name} debe ser int o float")
    return data
