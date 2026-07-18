"""Motor ABM transparente con cuadrícula y activación aleatoria."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import numpy as np
from numpy.random import Generator, SeedSequence

from .agents import Bee, BeeState, Flower, FlowerSex
from .config import load_config, validate_config
from .layouts import generate_layout
from .metrics import calculate_metrics, calculate_time_metrics
from .utils import bounded_normal_int, clamp, moore_neighbors, weighted_choice


class PollinationModel:
    """Simula flores estacionarias y abejas móviles sin depender de Mesa."""

    def __init__(self, config: Mapping[str, Any] | str | Path) -> None:
        """Inicializa ambiente y agentes a partir de un mapeo o un YAML."""

        self.config = (
            load_config(config) if isinstance(config, (str, Path)) else validate_config(config)
        )
        self.current_tick = 0
        self.history: list[dict[str, float | int]] = []
        self.cell_visits: dict[tuple[int, int], int] = defaultdict(int)

        master_sequence = SeedSequence(self.config["seed"])
        sequences = master_sequence.spawn(self.config["n_bees"] + 1)
        self.rng: Generator = np.random.default_rng(sequences[0])
        self.flowers = self._create_flowers()
        self.flowers_by_cell: dict[tuple[int, int], list[Flower]] = defaultdict(list)
        for flower in self.flowers:
            self.flowers_by_cell[flower.position].append(flower)
        self.bees = self._create_bees(sequences[1:])

    @property
    def female_flowers(self) -> list[Flower]:
        """Vista de las flores femeninas."""

        return [flower for flower in self.flowers if flower.sex is FlowerSex.FEMALE]

    @property
    def male_flowers(self) -> list[Flower]:
        """Vista de las flores masculinas."""

        return [flower for flower in self.flowers if flower.sex is FlowerSex.MALE]

    @property
    def tick(self) -> int:
        """Alias del siguiente tick que será ejecutado."""

        return self.current_tick

    @property
    def metrics_history(self) -> list[dict[str, float | int]]:
        """Alias de solo lectura convencional para la serie temporal."""

        return self.history

    @property
    def final_metrics(self) -> dict[str, Any]:
        """Resumen actual compatible con consumidores de resultados."""

        return self.get_final_metrics()

    def flowers_at(self, position: tuple[int, int]) -> tuple[Flower, ...]:
        """Consulta las flores estacionarias de una celda."""

        self._validate_position(position)
        return tuple(self.flowers_by_cell.get(position, ()))

    def bees_at(self, position: tuple[int, int]) -> tuple[Bee, ...]:
        """Consulta las abejas presentes en una celda."""

        self._validate_position(position)
        return tuple(bee for bee in self.bees if bee.position == position)

    def cell_state(self, position: tuple[int, int]) -> dict[str, Any]:
        """Resume recursos, agentes y visitas acumuladas de una celda."""

        flowers = self.flowers_at(position)
        return {
            "position": position,
            "open_male_flowers": tuple(
                flower for flower in flowers if flower.sex is FlowerSex.MALE and flower.is_open
            ),
            "receptive_female_flowers": tuple(
                flower
                for flower in flowers
                if flower.sex is FlowerSex.FEMALE and flower.is_receptive
            ),
            "closed_flowers": tuple(flower for flower in flowers if not flower.is_open),
            "available_pollen": float(
                sum(flower.available_pollen or 0.0 for flower in flowers)
            ),
            "bees": self.bees_at(position),
            "accumulated_visits": int(self.cell_visits.get(position, 0)),
        }

    def _validate_position(self, position: tuple[int, int]) -> None:
        x, y = position
        if not (0 <= x < self.config["grid_width"] and 0 <= y < self.config["grid_height"]):
            raise ValueError(f"Posición fuera de la cuadrícula: {position}")

    def _create_flowers(self) -> list[Flower]:
        placements = generate_layout(
            layout=self.config["layout"],
            width=self.config["grid_width"],
            height=self.config["grid_height"],
            total_flowers=self.config["total_flowers"],
            female_proportion=self.config["female_proportion"],
            rng=self.rng,
        )
        last_tick = self.config["simulation_ticks"] - 1
        flowers: list[Flower] = []
        for unique_id, placement in enumerate(placements):
            is_male = placement.sex is FlowerSex.MALE
            mean = self.config["bloom_mean_male" if is_male else "bloom_mean_female"]
            standard_deviation = self.config[
                "bloom_std_male" if is_male else "bloom_std_female"
            ]
            open_tick = bounded_normal_int(self.rng, mean, standard_deviation, 0, last_tick)
            flowers.append(
                Flower(
                    unique_id=unique_id,
                    position=placement.position,
                    sex=placement.sex,
                    open_tick=open_tick,
                    open_duration=self.config[
                        "open_duration_male" if is_male else "open_duration_female"
                    ],
                    receptive_duration=(
                        self.config["open_duration_male"]
                        if is_male
                        else self.config["receptive_duration_female"]
                    ),
                    pollen_produced=self.config["initial_pollen_male"] if is_male else 0.0,
                    pollination_threshold=self.config["pollination_threshold"],
                )
            )
        return flowers

    def _create_bees(self, sequences: list[SeedSequence]) -> list[Bee]:
        bees: list[Bee] = []
        for unique_id, sequence in enumerate(sequences):
            position = (
                int(self.rng.integers(0, self.config["grid_width"])),
                int(self.rng.integers(0, self.config["grid_height"])),
            )
            preference = FlowerSex.MALE if self.rng.random() < 0.5 else FlowerSex.FEMALE
            bees.append(
                Bee(
                    unique_id=unique_id,
                    position=position,
                    preferred_sex=preference,
                    rng=np.random.default_rng(sequence),
                )
            )
        return bees

    def step(self) -> dict[str, float | int]:
        """Actualiza flores primero y activa las abejas en orden aleatorio."""

        if self.current_tick >= self.config["simulation_ticks"]:
            raise RuntimeError("La simulación ya alcanzó simulation_ticks")
        for flower in self.flowers:
            flower.update(self.current_tick)
        if self.bees:
            activation_order = self.rng.permutation(len(self.bees))
            for index in activation_order:
                self._activate_bee(self.bees[int(index)])
        record = calculate_time_metrics(self, self.current_tick)
        self.history.append(record)
        self.current_tick += 1
        if self.current_tick == self.config["simulation_ticks"]:
            for bee in self.bees:
                bee.state = BeeState.INACTIVE
        return record

    def run(self, n_ticks: int | None = None) -> dict[str, Any]:
        """Ejecuta ticks restantes o una cantidad acotada y devuelve métricas."""

        remaining = self.config["simulation_ticks"] - self.current_tick
        steps = remaining if n_ticks is None else n_ticks
        if isinstance(steps, bool) or not isinstance(steps, int) or steps < 0:
            raise ValueError("n_ticks debe ser un entero no negativo")
        if steps > remaining:
            raise ValueError("n_ticks excede los ticks restantes")
        for _ in range(steps):
            self.step()
        return self.get_final_metrics()

    def get_final_metrics(self) -> dict[str, Any]:
        """Obtiene las salidas actuales sin modificar el modelo."""

        return calculate_metrics(self)

    get_metrics = get_final_metrics

    def _activate_bee(self, bee: Bee) -> None:
        bee.state = BeeState.SEARCHING
        candidates = [
            flower for flower in self.flowers_by_cell.get(bee.position, []) if flower.is_open
        ]
        if len(candidates) > self.config["flowers_examined_per_tick"]:
            selected_indices = bee.rng.choice(
                len(candidates),
                size=self.config["flowers_examined_per_tick"],
                replace=False,
            )
            candidates = [candidates[int(index)] for index in selected_indices]
        flower = self._select_flower(bee, candidates)
        if flower is None:
            bee.record_unsatisfactory_search()
            self._maybe_move(bee, no_suitable_flower=True)
            return

        bee.state = BeeState.VISITING
        flower.register_visit()
        bee_amount = 0.0
        if flower.sex is FlowerSex.MALE:
            bee_amount = bee.collect_pollen(flower, self.config["pollen_removal_fraction"])
        elif flower.is_receptive:
            bee_amount = bee.deposit_pollen(flower, self.config["pollen_deposition_fraction"])
        satisfactory = bee_amount > 0.0
        bee.record_visit(flower, satisfactory=satisfactory)
        self.cell_visits[bee.position] += 1
        bee.groom(self.config["grooming_fraction"])
        bee.switch_preference(
            self.config["p_switch_male_to_female"],
            self.config["p_switch_female_to_male"],
        )
        self._maybe_move(bee, no_suitable_flower=False)

    def _select_flower(self, bee: Bee, candidates: list[Flower]) -> Flower | None:
        weights: list[float] = []
        initial_pollen = max(float(self.config["initial_pollen_male"]), 1e-12)
        for flower in candidates:
            preference = (
                self.config["preference_weight"] if flower.sex is bee.preferred_sex else 1.0
            )
            if flower.sex is FlowerSex.MALE:
                resource = clamp(float(flower.available_pollen or 0.0) / initial_pollen, 0.0, 1.0)
            else:
                resource = 1.0 if flower.is_receptive else 0.0
            weights.append(max(0.0, preference * resource))
        return weighted_choice(candidates, weights, bee.rng)

    def _effective_move_probability(self, bee: Bee, no_suitable_flower: bool) -> float:
        threshold = self.config["dissatisfaction_threshold"]
        if bee.consecutive_unsatisfactory_visits >= threshold:
            return 1.0
        normalized = bee.consecutive_unsatisfactory_visits / threshold
        absence_bonus = self.config["dissatisfaction_factor"] if no_suitable_flower else 0.0
        return clamp(
            self.config["prob_move_base"]
            + self.config["dissatisfaction_factor"] * normalized
            + absence_bonus,
            0.0,
            1.0,
        )

    def _maybe_move(self, bee: Bee, no_suitable_flower: bool) -> bool:
        if bee.rng.random() >= self._effective_move_probability(bee, no_suitable_flower):
            bee.state = BeeState.SEARCHING
            return False
        neighbors = moore_neighbors(
            bee.position,
            self.config["grid_width"],
            self.config["grid_height"],
            self.config["toroidal"],
        )
        if not neighbors:
            bee.state = BeeState.SEARCHING
            return False
        if self.config["movement_strategy"] == "uniform":
            destination = neighbors[int(bee.rng.integers(0, len(neighbors)))]
        else:
            weights = [
                float(sum(flower.is_open for flower in self.flowers_by_cell.get(cell, [])))
                for cell in neighbors
            ]
            destination = weighted_choice(neighbors, weights, bee.rng)
            if destination is None:
                destination = neighbors[int(bee.rng.integers(0, len(neighbors)))]
        if self.config["toroidal"]:
            old_x, old_y = bee.position
            dx = abs(destination[0] - old_x)
            dy = abs(destination[1] - old_y)
            dx = min(dx, self.config["grid_width"] - dx)
            dy = min(dy, self.config["grid_height"] - dy)
            bee.position = destination
            bee.distance_travelled += float(np.hypot(dx, dy))
            bee.state = BeeState.MOVING
        else:
            bee.move_to(destination)
        return True


# Nombre corto compatible con ejemplos académicos.
Model = PollinationModel
