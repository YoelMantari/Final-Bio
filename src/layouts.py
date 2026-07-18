"""Generadores independientes de las cuatro configuraciones del cultivo."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from numpy.random import Generator

from .agents import FlowerSex
from .utils import Position, make_rng

LAYOUT_NAMES = ("uniform", "checkerboard", "strip", "cluster")


@dataclass(frozen=True, slots=True)
class FlowerPlacement:
    """Asignación inmutable de sexo floral a una celda."""

    position: Position
    sex: FlowerSex

    def as_dict(self) -> dict[str, object]:
        """Convierte la asignación en un diccionario serializable."""

        return {"position": self.position, "sex": self.sex.value}


def _validate_layout_inputs(
    width: int,
    height: int,
    total_flowers: int,
    female_proportion: float,
) -> None:
    if width <= 0 or height <= 0:
        raise ValueError("width y height deben ser positivos")
    if total_flowers < 0:
        raise ValueError("total_flowers debe ser no negativo")
    if not 0 <= female_proportion <= 1:
        raise ValueError("female_proportion debe pertenecer a [0, 1]")


def _sample_positions(cells: list[Position], count: int, rng: Generator) -> list[Position]:
    """Muestrea con reemplazo porque una celda admite varias flores."""

    if count == 0:
        return []
    indices = rng.integers(0, len(cells), size=count)
    return [cells[int(index)] for index in indices]


def _placements_from_regions(
    width: int,
    height: int,
    total_flowers: int,
    female_proportion: float,
    female_cells: list[Position],
    male_cells: list[Position],
    rng: Generator,
) -> list[FlowerPlacement]:
    _validate_layout_inputs(width, height, total_flowers, female_proportion)
    all_cells = [(x, y) for x in range(width) for y in range(height)]
    female_cells = female_cells or all_cells
    male_cells = male_cells or all_cells
    n_female = int(round(total_flowers * female_proportion))
    n_male = total_flowers - n_female
    placements = [
        FlowerPlacement(position, FlowerSex.FEMALE)
        for position in _sample_positions(female_cells, n_female, rng)
    ]
    placements.extend(
        FlowerPlacement(position, FlowerSex.MALE)
        for position in _sample_positions(male_cells, n_male, rng)
    )
    if placements:
        order = rng.permutation(len(placements))
        placements = [placements[int(index)] for index in order]
    return placements


def generate_uniform_layout(
    width: int,
    height: int,
    total_flowers: int,
    female_proportion: float,
    rng: Generator | None = None,
) -> list[FlowerPlacement]:
    """Distribuye ambos sexos por toda la cuadrícula."""

    generator = rng or make_rng()
    cells = [(x, y) for x in range(width) for y in range(height)]
    return _placements_from_regions(
        width, height, total_flowers, female_proportion, cells, cells, generator
    )


def generate_checkerboard_layout(
    width: int,
    height: int,
    total_flowers: int,
    female_proportion: float,
    rng: Generator | None = None,
) -> list[FlowerPlacement]:
    """Alterna celdas de predominio femenino y masculino como un tablero."""

    generator = rng or make_rng()
    female_cells = [(x, y) for x in range(width) for y in range(height) if (x + y) % 2]
    male_cells = [(x, y) for x in range(width) for y in range(height) if not (x + y) % 2]
    return _placements_from_regions(
        width, height, total_flowers, female_proportion, female_cells, male_cells, generator
    )


def generate_strip_layout(
    width: int,
    height: int,
    total_flowers: int,
    female_proportion: float,
    rng: Generator | None = None,
) -> list[FlowerPlacement]:
    """Intercala franjas verticales masculinas entre zonas femeninas."""

    generator = rng or make_rng()
    stripe_spacing = max(2, int(round(1.0 / max(1e-12, 1.0 - female_proportion))))
    stripe_spacing = min(width, stripe_spacing)
    male_cells = [(x, y) for x in range(width) for y in range(height) if x % stripe_spacing == 0]
    female_cells = [(x, y) for x in range(width) for y in range(height) if x % stripe_spacing != 0]
    return _placements_from_regions(
        width, height, total_flowers, female_proportion, female_cells, male_cells, generator
    )


def generate_cluster_layout(
    width: int,
    height: int,
    total_flowers: int,
    female_proportion: float,
    rng: Generator | None = None,
) -> list[FlowerPlacement]:
    """Concentra donantes masculinos en una región compacta del extremo izquierdo."""

    generator = rng or make_rng()
    all_cells = [(x, y) for x in range(width) for y in range(height)]
    male_fraction = 1.0 - female_proportion
    cluster_width = max(1, min(width, int(round(width * max(male_fraction, 1.0 / width)))))
    male_cells = [(x, y) for x, y in all_cells if x < cluster_width]
    female_cells = [(x, y) for x, y in all_cells if x >= cluster_width]
    return _placements_from_regions(
        width, height, total_flowers, female_proportion, female_cells, male_cells, generator
    )


_GENERATORS: dict[str, Callable[..., list[FlowerPlacement]]] = {
    "uniform": generate_uniform_layout,
    "checkerboard": generate_checkerboard_layout,
    "strip": generate_strip_layout,
    "cluster": generate_cluster_layout,
}


def generate_layout(
    layout: str,
    width: int,
    height: int,
    total_flowers: int,
    female_proportion: float,
    rng: Generator | None = None,
) -> list[FlowerPlacement]:
    """Despacha por nombre y conserva exactamente el total y la razón redondeada."""

    try:
        generator = _GENERATORS[layout]
    except KeyError as error:
        choices = ", ".join(LAYOUT_NAMES)
        raise ValueError(f"layout desconocido {layout!r}; use uno de: {choices}") from error
    return generator(width, height, total_flowers, female_proportion, rng)


# Alias breves útiles en notebooks y pruebas.
uniform_layout = generate_uniform_layout
checkerboard_layout = generate_checkerboard_layout
strip_layout = generate_strip_layout
cluster_layout = generate_cluster_layout
