"""Métricas finales, temporales y de balance de masa del ABM."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np

from .agents import FlowerSex

if TYPE_CHECKING:
    from .model import PollinationModel


def pollen_mass_balance(model: "PollinationModel") -> dict[str, float]:
    """Desglosa todos los reservorios de polen del modelo."""

    initial = float(sum(flower.pollen_produced for flower in model.male_flowers))
    remaining = float(sum(flower.available_pollen or 0.0 for flower in model.male_flowers))
    on_bodies = float(sum(bee.body_pollen for bee in model.bees))
    stored = float(sum(bee.stored_pollen for bee in model.bees))
    deposited = float(sum(flower.pollen_received for flower in model.female_flowers))
    accounted = remaining + on_bodies + stored + deposited
    return {
        "pollen_initial": initial,
        "pollen_remaining_in_male_flowers": remaining,
        "pollen_on_bee_bodies": on_bodies,
        "pollen_stored_after_grooming": stored,
        "pollen_deposited_on_female_flowers": deposited,
        "pollen_accounted": accounted,
        "pollen_balance_error": initial - accounted,
    }


def calculate_metrics(model: "PollinationModel") -> dict[str, Any]:
    """Calcula salidas finitas incluso para poblaciones vacías."""

    females = model.female_flowers
    males = model.male_flowers
    pollen_received = np.asarray([flower.pollen_received for flower in females], dtype=float)
    pollinated = sum(flower.pollinated for flower in females)
    female_count = len(females)
    male_count = len(males)
    success = pollinated / female_count if female_count else 0.0
    female_visits = sum(flower.visits for flower in females)
    male_visits = sum(flower.visits for flower in males)
    total_distance = sum(bee.distance_travelled for bee in model.bees)
    body_pollen = sum(bee.body_pollen for bee in model.bees)

    success_history = [float(row["pollination_success_percentage"]) for row in model.history]
    rates = np.diff([0.0, *success_history]) if success_history else np.asarray([0.0])
    tick_50 = next(
        (
            int(row["tick"])
            for row in model.history
            if row["pollination_success_percentage"] >= 50.0
        ),
        -1,
    )
    metrics: dict[str, Any] = {
        "tick": model.current_tick,
        "layout": model.config["layout"],
        "seed": model.config["seed"],
        "number_of_female_flowers": female_count,
        "number_of_male_flowers": male_count,
        "number_of_pollinated_female_flowers": int(pollinated),
        # A finite numerical placeholder keeps batch files rectangular, while
        # this flag preserves the scientific distinction between 0% and an
        # undefined percentage when there are no female flowers.
        "pollination_success_defined": bool(female_count > 0),
        "pollination_success": float(success),
        "pollination_success_percentage": float(100.0 * success),
        "mean_pollen_received": float(pollen_received.mean()) if female_count else 0.0,
        "median_pollen_received": float(np.median(pollen_received)) if female_count else 0.0,
        "total_pollen_deposited": float(pollen_received.sum()),
        "visits_per_female_flower": float(female_visits / female_count) if female_count else 0.0,
        "visits_per_male_flower": float(male_visits / male_count) if male_count else 0.0,
        "proportion_of_unvisited_female_flowers": (
            float(sum(flower.visits == 0 for flower in females) / female_count)
            if female_count
            else 0.0
        ),
        "total_visits": int(sum(bee.total_visits for bee in model.bees)),
        "mean_bee_distance": float(total_distance / len(model.bees)) if model.bees else 0.0,
        "mean_body_pollen": float(body_pollen / len(model.bees)) if model.bees else 0.0,
        "maximum_pollination_rate_during_time": float(np.max(rates)),
        "tick_when_50_percent_pollination_is_reached": tick_50,
    }
    metrics.update(pollen_mass_balance(model))
    return metrics


def calculate_time_metrics(model: "PollinationModel", tick: int) -> dict[str, float | int]:
    """Resume el estado posterior a la activación de abejas de un tick."""

    females = model.female_flowers
    count = len(females)
    pollinated = sum(flower.pollinated for flower in females)
    pollen = sum(flower.pollen_received for flower in females)
    return {
        "tick": tick,
        "number_of_pollinated_female_flowers": int(pollinated),
        "pollination_success_percentage": float(100.0 * pollinated / count) if count else 0.0,
        "mean_pollen_received": float(pollen / count) if count else 0.0,
        "total_pollen_deposited": float(pollen),
        "total_visits": int(sum(bee.total_visits for bee in model.bees)),
    }
