"""Agentes florales y polinizadores del modelo basado en agentes."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

import numpy as np
from numpy.random import Generator

from .utils import Position, clamp


class FlowerSex(str, Enum):
    """Sexos florales representados en el cultivo dioico."""

    MALE = "male"
    FEMALE = "female"


class FlowerState(str, Enum):
    """Estados fenológicos observables de una flor."""

    BUD = "BUD"
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    POLLINATED = "POLLINATED"


class BeeState(str, Enum):
    """Estados de actividad de una abeja."""

    SEARCHING = "SEARCHING"
    VISITING = "VISITING"
    MOVING = "MOVING"
    GROOMING = "GROOMING"
    INACTIVE = "INACTIVE"


@dataclass(slots=True)
class Flower:
    """Flor estacionaria que produce o recibe polen en unidades relativas."""

    unique_id: int
    position: Position
    sex: FlowerSex | str
    open_tick: int
    open_duration: int
    receptive_duration: int
    pollen_produced: float = 0.0
    pollination_threshold: float = 100.0
    state: FlowerState = FlowerState.BUD
    available_pollen: float | None = None
    pollen_received: float = 0.0
    visits: int = 0
    male_visits: int = 0
    female_visits: int = 0
    pollinated: bool = False
    current_tick: int = -1

    def __post_init__(self) -> None:
        """Normaliza enumeraciones y comprueba invariantes locales."""

        self.sex = FlowerSex(self.sex)
        if self.unique_id < 0:
            raise ValueError("unique_id debe ser no negativo")
        if self.open_tick < 0 or self.open_duration < 0 or self.receptive_duration < 0:
            raise ValueError("Los tiempos florales deben ser no negativos")
        if self.pollen_produced < 0 or self.pollination_threshold < 0:
            raise ValueError("Las cantidades de polen deben ser no negativas")
        if self.available_pollen is None:
            self.available_pollen = self.pollen_produced if self.sex is FlowerSex.MALE else 0.0
        if self.available_pollen < 0 or self.pollen_received < 0:
            raise ValueError("El polen disponible y recibido debe ser no negativo")
        self._refresh_pollinated()

    @property
    def id(self) -> int:
        """Alias de lectura para integraciones que usan ``id``."""

        return self.unique_id

    @property
    def phenological_state(self) -> FlowerState:
        """Estado fenológico actual."""

        return self.state

    @property
    def scheduled_opening_time(self) -> int:
        """Tick programado de apertura."""

        return self.open_tick

    @property
    def is_open(self) -> bool:
        """Indica si la flor admite una visita en el tick actual."""

        return self.state in (FlowerState.OPEN, FlowerState.POLLINATED)

    @property
    def is_receptive(self) -> bool:
        """Indica si una flor femenina abierta aún puede recibir polen."""

        return (
            self.sex is FlowerSex.FEMALE
            and self.is_open
            and self.current_tick < self.open_tick + self.receptive_duration
        )

    def update(self, tick: int) -> None:
        """Actualiza primero la fenología; las abejas actúan después."""

        if tick < 0:
            raise ValueError("tick debe ser no negativo")
        self.current_tick = tick
        if tick < self.open_tick:
            self.state = FlowerState.BUD
        elif tick >= self.open_tick + self.open_duration:
            self.state = FlowerState.CLOSED
        elif self.sex is FlowerSex.FEMALE and self.pollinated:
            self.state = FlowerState.POLLINATED
        else:
            self.state = FlowerState.OPEN

    update_state = update

    def remove_pollen(self, fraction: float) -> float:
        """Retira una fracción conservativa del polen masculino disponible."""

        if not 0 <= fraction <= 1:
            raise ValueError("fraction debe pertenecer a [0, 1]")
        if self.sex is not FlowerSex.MALE or not self.is_open:
            return 0.0
        available = max(0.0, float(self.available_pollen))
        removed = min(available, fraction * available)
        self.available_pollen = max(0.0, available - removed)
        return removed

    def receive_pollen(self, amount: float) -> float:
        """Añade polen a una flor femenina receptiva y actualiza su indicador."""

        if amount < 0:
            raise ValueError("amount debe ser no negativo")
        if not self.is_receptive:
            return 0.0
        deposited = float(amount)
        self.pollen_received += deposited
        self._refresh_pollinated()
        if self.pollinated and self.is_open:
            self.state = FlowerState.POLLINATED
        return deposited

    def register_visit(self) -> None:
        """Registra una visita de acuerdo con el sexo de esta flor."""

        self.visits += 1
        if self.sex is FlowerSex.MALE:
            self.male_visits += 1
        else:
            self.female_visits += 1

    def _refresh_pollinated(self) -> None:
        if self.sex is FlowerSex.FEMALE and self.pollen_received >= self.pollination_threshold:
            self.pollinated = True


@dataclass(slots=True)
class Bee:
    """Abeja móvil que recoge, transporta, deposita y acicala polen."""

    unique_id: int
    position: Position
    rng: Generator = field(default_factory=np.random.default_rng, repr=False)
    body_pollen: float = 0.0
    stored_pollen: float = 0.0
    preferred_sex: FlowerSex | str = FlowerSex.MALE
    satisfaction: float = 0.0
    consecutive_unsatisfactory_visits: int = 0
    total_visits: int = 0
    male_visits: int = 0
    female_visits: int = 0
    distance_travelled: float = 0.0
    state: BeeState = BeeState.SEARCHING

    def __post_init__(self) -> None:
        """Comprueba el estado inicial del agente."""

        self.preferred_sex = FlowerSex(self.preferred_sex)
        if self.unique_id < 0:
            raise ValueError("unique_id debe ser no negativo")
        if self.body_pollen < 0 or self.stored_pollen < 0:
            raise ValueError("El polen de la abeja debe ser no negativo")

    @property
    def id(self) -> int:
        """Alias de lectura para integraciones que usan ``id``."""

        return self.unique_id

    @property
    def pollen_removed(self) -> float:
        """Polen acicalado que dejó de ser transferible."""

        return self.stored_pollen

    @property
    def floral_preference(self) -> FlowerSex:
        """Preferencia floral vigente."""

        return self.preferred_sex

    @property
    def unsuccessful_visits(self) -> int:
        """Número consecutivo de visitas o búsquedas no satisfactorias."""

        return self.consecutive_unsatisfactory_visits

    def collect_pollen(self, flower: Flower, fraction: float) -> float:
        """Recoge polen de una flor masculina sin crear ni destruir masa."""

        removed = flower.remove_pollen(fraction)
        self.body_pollen += removed
        self.body_pollen = max(0.0, self.body_pollen)
        return removed

    def deposit_pollen(self, flower: Flower, fraction: float) -> float:
        """Deposita una fracción del polen corporal en una hembra receptiva."""

        if not 0 <= fraction <= 1:
            raise ValueError("fraction debe pertenecer a [0, 1]")
        available = max(0.0, self.body_pollen)
        proposed = min(available, fraction * available)
        deposited = flower.receive_pollen(proposed)
        self.body_pollen = max(0.0, available - deposited)
        return deposited

    def groom(self, fraction: float) -> float:
        """Transfiere polen corporal a almacenamiento no transferible."""

        if not 0 <= fraction <= 1:
            raise ValueError("fraction debe pertenecer a [0, 1]")
        self.state = BeeState.GROOMING
        available = max(0.0, self.body_pollen)
        groomed = min(available, fraction * available)
        self.body_pollen = max(0.0, available - groomed)
        self.stored_pollen += groomed
        return groomed

    def switch_preference(
        self,
        probability_male_to_female: float,
        probability_female_to_male: float,
    ) -> bool:
        """Cambia de preferencia mediante el generador exclusivo de la abeja."""

        if not 0 <= probability_male_to_female <= 1:
            raise ValueError("La probabilidad male→female debe pertenecer a [0, 1]")
        if not 0 <= probability_female_to_male <= 1:
            raise ValueError("La probabilidad female→male debe pertenecer a [0, 1]")
        probability = (
            probability_male_to_female
            if self.preferred_sex is FlowerSex.MALE
            else probability_female_to_male
        )
        if self.rng.random() < probability:
            self.preferred_sex = (
                FlowerSex.FEMALE if self.preferred_sex is FlowerSex.MALE else FlowerSex.MALE
            )
            return True
        return False

    def record_visit(self, flower: Flower, satisfactory: bool) -> None:
        """Actualiza contadores y nivel de satisfacción después de una visita."""

        self.total_visits += 1
        if flower.sex is FlowerSex.MALE:
            self.male_visits += 1
        else:
            self.female_visits += 1
        if satisfactory:
            self.satisfaction = 1.0
            self.consecutive_unsatisfactory_visits = 0
        else:
            self.record_unsatisfactory_search()

    def record_unsatisfactory_search(self) -> None:
        """Registra que no se obtuvo recurso transferible."""

        self.consecutive_unsatisfactory_visits += 1
        self.satisfaction = 1.0 / (1.0 + self.consecutive_unsatisfactory_visits)

    def move_to(self, destination: Position) -> float:
        """Mueve la abeja y devuelve la distancia euclidiana recorrida."""

        old_x, old_y = self.position
        new_x, new_y = destination
        distance = float(np.hypot(new_x - old_x, new_y - old_y))
        self.position = destination
        self.distance_travelled += distance
        self.state = BeeState.MOVING
        return distance
