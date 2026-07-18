"""Pruebas de dimensión, proporción y patrón de los diseños."""

import numpy as np
import pytest

from src.agents import FlowerSex
from src.layouts import LAYOUT_NAMES, generate_layout


@pytest.mark.parametrize("layout", LAYOUT_NAMES)
def test_each_layout_has_exact_size_and_approximate_female_ratio(layout: str) -> None:
    placements = generate_layout(layout, 10, 8, 101, 0.61, np.random.default_rng(50))
    assert len(placements) == 101
    females = sum(item.sex is FlowerSex.FEMALE for item in placements)
    assert females == round(101 * 0.61)
    assert all(0 <= item.position[0] < 10 and 0 <= item.position[1] < 8 for item in placements)


def test_layout_is_reproducible() -> None:
    first = generate_layout("uniform", 5, 5, 20, 0.6, np.random.default_rng(9))
    second = generate_layout("uniform", 5, 5, 20, 0.6, np.random.default_rng(9))
    assert first == second


def test_unknown_layout_is_rejected() -> None:
    with pytest.raises(ValueError, match="layout desconocido"):
        generate_layout("diagonal", 5, 5, 20, 0.6)


def test_model_cell_queries_expose_required_environment_state() -> None:
    from pathlib import Path

    from src.config import load_config
    from src.model import PollinationModel

    config = load_config(Path(__file__).parents[1] / "config" / "base_config.yaml")
    config.update({"grid_width": 3, "grid_height": 3, "total_flowers": 12, "n_bees": 2})
    model = PollinationModel(config)
    state = model.cell_state((0, 0))
    assert set(state) == {
        "position",
        "open_male_flowers",
        "receptive_female_flowers",
        "closed_flowers",
        "available_pollen",
        "bees",
        "accumulated_visits",
    }
