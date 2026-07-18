"""Pruebas de reproducibilidad integral mediante SeedSequence."""

from pathlib import Path

from src.config import load_config
from src.model import PollinationModel

BASE_CONFIG = Path(__file__).parents[1] / "config" / "base_config.yaml"


def small_config(seed: int) -> dict[str, object]:
    config = load_config(BASE_CONFIG)
    config.update(
        {
            "grid_width": 7,
            "grid_height": 7,
            "total_flowers": 80,
            "n_bees": 12,
            "simulation_ticks": 50,
            "bloom_mean_male": 3,
            "bloom_mean_female": 3,
            "bloom_std_male": 1,
            "bloom_std_female": 1,
            "open_duration_male": 47,
            "open_duration_female": 47,
            "receptive_duration_female": 47,
            "seed": seed,
        }
    )
    return config


def test_same_seed_reproduces_agents_history_and_metrics() -> None:
    first = PollinationModel(small_config(300))
    second = PollinationModel(small_config(300))
    first_result = first.run()
    second_result = second.run()
    assert first_result == second_result
    assert first.history == second.history
    assert [bee.position for bee in first.bees] == [bee.position for bee in second.bees]


def test_different_seed_changes_stochastic_trajectory() -> None:
    first = PollinationModel(small_config(300))
    second = PollinationModel(small_config(301))
    first.run()
    second.run()
    assert first.history != second.history or [bee.position for bee in first.bees] != [
        bee.position for bee in second.bees
    ]
