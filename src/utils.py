"""Utilidades numéricas, espaciales y de reproducibilidad del modelo."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import TypeVar

import numpy as np
from numpy.random import Generator, SeedSequence

T = TypeVar("T")
Position = tuple[int, int]


def clamp(value: float, lower: float, upper: float) -> float:
    """Limita ``value`` al intervalo cerrado ``[lower, upper]``."""

    if lower > upper:
        raise ValueError("lower no puede ser mayor que upper")
    return max(lower, min(upper, value))


def make_rng(seed: int | SeedSequence | None = None) -> Generator:
    """Crea el único tipo de generador aleatorio utilizado por el proyecto."""

    return np.random.default_rng(seed)


def spawn_seed_sequences(master_seed: int, n: int) -> list[SeedSequence]:
    """Deriva ``n`` secuencias independientes de una semilla maestra."""

    if n < 0:
        raise ValueError("n debe ser no negativo")
    return SeedSequence(master_seed).spawn(n)


def spawn_run_seeds(master_seed: int, n: int) -> list[int]:
    """Devuelve semillas enteras reproducibles para ejecuciones independientes."""

    return [
        int(sequence.generate_state(1, dtype=np.uint32)[0])
        for sequence in spawn_seed_sequences(master_seed, n)
    ]


def bounded_normal_int(
    rng: Generator,
    mean: float,
    standard_deviation: float,
    lower: int,
    upper: int,
) -> int:
    """Muestrea una normal y limita el entero resultante al intervalo indicado."""

    if lower > upper:
        raise ValueError("lower no puede ser mayor que upper")
    sampled = mean if standard_deviation == 0 else rng.normal(mean, standard_deviation)
    return int(clamp(float(round(sampled)), float(lower), float(upper)))


def weighted_choice(items: Sequence[T], weights: Iterable[float], rng: Generator) -> T | None:
    """Elige un elemento usando pesos no negativos; devuelve ``None`` sin masa."""

    if not items:
        return None
    values = np.asarray(list(weights), dtype=float)
    if values.shape != (len(items),):
        raise ValueError("Debe existir exactamente un peso por elemento")
    if not np.all(np.isfinite(values)) or np.any(values < 0):
        raise ValueError("Los pesos deben ser finitos y no negativos")
    total = float(values.sum())
    if total <= 0:
        return None
    probabilities = values / total
    return items[int(rng.choice(len(items), p=probabilities))]


def moore_neighbors(
    position: Position,
    width: int,
    height: int,
    toroidal: bool = False,
) -> list[Position]:
    """Obtiene las hasta ocho celdas vecinas sin duplicados."""

    x, y = position
    neighbors: list[Position] = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            candidate_x, candidate_y = x + dx, y + dy
            if toroidal:
                candidate = (candidate_x % width, candidate_y % height)
                if candidate != position and candidate not in neighbors:
                    neighbors.append(candidate)
            elif 0 <= candidate_x < width and 0 <= candidate_y < height:
                neighbors.append((candidate_x, candidate_y))
    return neighbors


def ensure_directory(path: str | Path) -> Path:
    """Crea de forma idempotente un directorio de salida y devuelve su ruta."""

    resolved = Path(path)
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved
