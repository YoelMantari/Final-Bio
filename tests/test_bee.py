"""Pruebas de transferencia, acicalamiento y preferencia de Bee."""

import numpy as np

from src.agents import Bee, Flower, FlowerSex


def test_collection_deposition_and_grooming() -> None:
    male = Flower(0, (0, 0), "male", 0, 10, 10, pollen_produced=100.0)
    female = Flower(1, (0, 0), "female", 0, 10, 10, pollination_threshold=5.0)
    male.update(0)
    female.update(0)
    bee = Bee(0, (0, 0), np.random.default_rng(10))

    assert bee.collect_pollen(male, 0.25) == 25.0
    assert male.available_pollen == 75.0
    assert bee.deposit_pollen(female, 0.20) == 5.0
    assert bee.body_pollen == 20.0
    assert female.pollen_received == 5.0
    assert female.pollinated
    assert bee.groom(0.10) == 2.0
    assert bee.body_pollen == 18.0
    assert bee.stored_pollen == 2.0


def test_preference_switches_with_probability_one() -> None:
    bee = Bee(0, (0, 0), np.random.default_rng(4), preferred_sex=FlowerSex.MALE)
    assert bee.switch_preference(1.0, 0.0)
    assert bee.preferred_sex is FlowerSex.FEMALE
    assert not bee.switch_preference(1.0, 0.0)


def test_move_records_valid_distance() -> None:
    bee = Bee(0, (1, 1), np.random.default_rng(1))
    distance = bee.move_to((2, 2))
    assert np.isclose(distance, np.sqrt(2.0))
    assert bee.position == (2, 2)
    assert np.isclose(bee.distance_travelled, np.sqrt(2.0))


def test_shared_switch_probability_is_supported_by_model_config() -> None:
    """El noveno parámetro LHS opcional controla ambas transiciones."""

    from pathlib import Path

    from src.config import load_config, validate_config

    config = load_config(Path(__file__).parents[1] / "config" / "base_config.yaml")
    config["p_switch_preference"] = 0.33
    normalized = validate_config(config)
    assert normalized["p_switch_male_to_female"] == 0.33
    assert normalized["p_switch_female_to_male"] == 0.33
