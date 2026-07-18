"""Pruebas físicas y casos límite del modelo completo."""

from pathlib import Path

import numpy as np

from src.config import load_config
from src.model import PollinationModel

BASE_CONFIG = Path(__file__).parents[1] / "config" / "base_config.yaml"


def compact_config(**overrides: object) -> dict[str, object]:
    config = load_config(BASE_CONFIG)
    config.update(
        {
            "grid_width": 6,
            "grid_height": 6,
            "total_flowers": 60,
            "n_bees": 8,
            "simulation_ticks": 35,
            "bloom_mean_male": 0,
            "bloom_mean_female": 0,
            "bloom_std_male": 0,
            "bloom_std_female": 0,
            "open_duration_male": 35,
            "open_duration_female": 35,
            "receptive_duration_female": 35,
        }
    )
    config.update(overrides)
    return config


def test_pollen_mass_is_conserved() -> None:
    model = PollinationModel(compact_config())
    result = model.run()
    assert abs(result["pollen_balance_error"]) < 1e-8
    assert all((flower.available_pollen or 0.0) >= 0 for flower in model.male_flowers)
    assert all(bee.body_pollen >= 0 and bee.stored_pollen >= 0 for bee in model.bees)


def test_no_female_no_male_and_no_bee_cases_are_finite() -> None:
    configurations = (
        compact_config(female_proportion=0.0),
        compact_config(female_proportion=1.0),
        compact_config(n_bees=0),
    )
    for config in configurations:
        result = PollinationModel(config).run()
        numeric = [value for value in result.values() if isinstance(value, (int, float))]
        assert all(np.isfinite(value) for value in numeric)
        assert abs(result["pollen_balance_error"]) < 1e-8

    no_female = PollinationModel(compact_config(female_proportion=0.0)).run()
    assert no_female["pollination_success_percentage"] == 0.0
    assert no_female["pollination_success_defined"] is False


def test_no_bees_means_no_visits_or_deposition() -> None:
    result = PollinationModel(compact_config(n_bees=0)).run()
    assert result["total_visits"] == 0
    assert result["total_pollen_deposited"] == 0.0


def test_normal_results_contain_no_nan_and_movements_stay_in_grid() -> None:
    model = PollinationModel(compact_config(movement_strategy="resource_weighted"))
    result = model.run()
    numeric = [value for value in result.values() if isinstance(value, (int, float))]
    assert all(np.isfinite(value) for value in numeric)
    assert all(
        0 <= bee.position[0] < model.config["grid_width"]
        and 0 <= bee.position[1] < model.config["grid_height"]
        for bee in model.bees
    )
