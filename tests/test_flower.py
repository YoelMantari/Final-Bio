"""Pruebas unitarias del agente Flower."""

from src.agents import Flower, FlowerSex, FlowerState


def test_flower_opens_remains_pollinated_and_closes() -> None:
    flower = Flower(
        unique_id=0,
        position=(1, 1),
        sex="female",
        open_tick=2,
        open_duration=4,
        receptive_duration=3,
        pollination_threshold=10.0,
    )
    flower.update(1)
    assert flower.state is FlowerState.BUD
    flower.update(2)
    assert flower.state is FlowerState.OPEN
    assert flower.receive_pollen(10.0) == 10.0
    assert flower.pollinated
    assert flower.state is FlowerState.POLLINATED
    flower.update(5)
    assert flower.is_open
    assert not flower.is_receptive
    flower.update(6)
    assert flower.state is FlowerState.CLOSED


def test_male_pollen_never_becomes_negative() -> None:
    flower = Flower(0, (0, 0), FlowerSex.MALE, 0, 10, 10, pollen_produced=20.0)
    flower.update(0)
    assert flower.remove_pollen(1.0) == 20.0
    assert flower.available_pollen == 0.0
    assert flower.remove_pollen(0.5) == 0.0
