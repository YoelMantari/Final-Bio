"""Modelo pedagógico basado en agentes para polinización de un cultivo dioico."""

from .agents import Bee, BeeState, Flower, FlowerSex, FlowerState
from .config import ConfigError, load_config, validate_config
from .model import PollinationModel

__all__ = [
    "Bee",
    "BeeState",
    "ConfigError",
    "Flower",
    "FlowerSex",
    "FlowerState",
    "PollinationModel",
    "load_config",
    "validate_config",
]

__version__ = "1.0.0"
