"""Visualización animada en tiempo real del modelo de polinización.

Ejemplo:
    python scripts/show_live_simulation.py --layout strip
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.colors import to_rgba

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import load_config  # noqa: E402
from src.model import PollinationModel  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Muestra una ejecución animada del modelo en una ventana de Matplotlib."
    )
    parser.add_argument(
        "--config",
        default="config/base_config.yaml",
        help="Archivo YAML del escenario (predeterminado: config/base_config.yaml).",
    )
    parser.add_argument(
        "--layout",
        choices=("uniform", "checkerboard", "strip", "cluster"),
        help="Sobrescribe el diseño espacial del YAML.",
    )
    parser.add_argument("--seed", type=int, help="Sobrescribe la semilla del YAML.")
    parser.add_argument(
        "--interval",
        type=int,
        default=80,
        help="Milisegundos entre cuadros (predeterminado: 80).",
    )
    parser.add_argument(
        "--steps-per-frame",
        type=int,
        default=4,
        help="Ticks simulados por cuadro (predeterminado: 4).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Valida tres cuadros sin abrir una ventana; útil para pruebas.",
    )
    parser.add_argument(
        "--export-frames",
        type=Path,
        help="Directorio donde guardar capturas representativas sin abrir la ventana.",
    )
    parser.add_argument(
        "--frame-ticks",
        default="0,200,400,800",
        help="Ticks separados por comas para --export-frames.",
    )
    return parser.parse_args()


class LiveSimulation:
    """Mantiene el modelo y los elementos gráficos de la animación."""

    MALE_OPEN = to_rgba("#2878B5", 0.90)
    FEMALE_RECEPTIVE = to_rgba("#E76F51", 0.86)
    FEMALE_POLLINATED = to_rgba("#2A9D60", 0.95)
    FLOWER_CLOSED = to_rgba("#9AA0A6", 0.25)

    def __init__(self, model: PollinationModel, steps_per_frame: int) -> None:
        self.model = model
        self.steps_per_frame = steps_per_frame
        self.total_ticks = int(model.config["simulation_ticks"])

        self.figure, (self.field_axis, self.curve_axis) = plt.subplots(
            1,
            2,
            figsize=(12.5, 7.2),
            gridspec_kw={"width_ratios": (1.55, 1.0)},
        )
        manager = getattr(self.figure.canvas, "manager", None)
        if manager is not None and hasattr(manager, "set_window_title"):
            manager.set_window_title("Simulación de polinización")
        self.figure.suptitle("Modelo basado en agentes: transferencia de polen")

        self._configure_field_axis()
        self._configure_curve_axis()
        self._create_artists()
        self.update_artists()
        self.figure.tight_layout(rect=(0, 0, 1, 0.95))

    @staticmethod
    def _offsets(flowers: list[object]) -> np.ndarray:
        """Separa visualmente flores que comparten una misma celda."""

        offsets: list[tuple[float, float]] = []
        jitter = ((-0.18, -0.18), (0.18, -0.18), (-0.18, 0.18), (0.18, 0.18))
        for flower in flowers:
            dx, dy = jitter[int(flower.unique_id) % len(jitter)]
            x, y = flower.position
            offsets.append((x + dx, y + dy))
        return np.asarray(offsets, dtype=float).reshape((-1, 2))

    def _configure_field_axis(self) -> None:
        width = int(self.model.config["grid_width"])
        height = int(self.model.config["grid_height"])
        axis = self.field_axis
        axis.set_title(f"Cultivo: diseño {self.model.config['layout']}")
        axis.set_xlim(-0.6, width - 0.4)
        axis.set_ylim(-0.6, height - 0.4)
        axis.set_aspect("equal", adjustable="box")
        axis.set_xlabel("X (celdas)")
        axis.set_ylabel("Y (celdas)")
        axis.set_xticks(range(width), minor=True)
        axis.set_yticks(range(height), minor=True)
        axis.grid(which="minor", color="#D9DDE1", linewidth=0.45, alpha=0.65)
        axis.tick_params(which="minor", bottom=False, left=False)

    def _configure_curve_axis(self) -> None:
        axis = self.curve_axis
        axis.set_title("Éxito de polinización")
        axis.set_xlim(0, self.total_ticks)
        axis.set_ylim(0, 100)
        axis.set_xlabel("Tick")
        axis.set_ylabel("Flores femeninas polinizadas (%)")
        axis.grid(alpha=0.25)

    def _create_artists(self) -> None:
        self.male_scatter = self.field_axis.scatter(
            *self._offsets(self.model.male_flowers).T,
            marker="^",
            s=38,
            label="Flor masculina",
            edgecolors="none",
        )
        self.female_scatter = self.field_axis.scatter(
            *self._offsets(self.model.female_flowers).T,
            marker="o",
            s=30,
            label="Flor femenina",
            edgecolors="none",
        )
        self.bee_scatter = self.field_axis.scatter(
            [],
            [],
            marker="X",
            s=72,
            c="#F4B942",
            edgecolors="#1F2933",
            linewidths=0.8,
            label="Abeja",
            zorder=5,
        )
        self.field_axis.legend(loc="upper left", framealpha=0.90)

        (self.success_line,) = self.curve_axis.plot([], [], color="#2A9D60", linewidth=2.2)
        self.status_text = self.curve_axis.text(
            0.03,
            0.96,
            "",
            transform=self.curve_axis.transAxes,
            va="top",
            ha="left",
            bbox={"boxstyle": "round,pad=0.45", "facecolor": "white", "alpha": 0.88},
        )

    def update_artists(self) -> tuple[object, ...]:
        male_colors = [
            self.MALE_OPEN if flower.is_open else self.FLOWER_CLOSED
            for flower in self.model.male_flowers
        ]
        female_colors = [
            self.FEMALE_POLLINATED
            if flower.pollinated
            else self.FEMALE_RECEPTIVE
            if flower.is_receptive
            else self.FLOWER_CLOSED
            for flower in self.model.female_flowers
        ]
        bee_offsets = np.asarray(
            [bee.position for bee in self.model.bees], dtype=float
        ).reshape((-1, 2))

        self.male_scatter.set_facecolors(male_colors)
        self.female_scatter.set_facecolors(female_colors)
        self.bee_scatter.set_offsets(bee_offsets)

        ticks = [int(row["tick"]) for row in self.model.history]
        success = [float(row["pollination_success_percentage"]) for row in self.model.history]
        self.success_line.set_data(ticks, success)

        if self.model.history:
            latest = self.model.history[-1]
            pollinated = int(latest["number_of_pollinated_female_flowers"])
            percentage = float(latest["pollination_success_percentage"])
            visits = int(latest["total_visits"])
        else:
            pollinated = 0
            percentage = 0.0
            visits = 0
        self.status_text.set_text(
            f"Tick: {self.model.current_tick}/{self.total_ticks}\n"
            f"Polinizadas: {pollinated}/{len(self.model.female_flowers)}\n"
            f"Éxito: {percentage:.2f}%\n"
            f"Visitas acumuladas: {visits:,}"
        )
        return (
            self.male_scatter,
            self.female_scatter,
            self.bee_scatter,
            self.success_line,
            self.status_text,
        )

    def advance(self, _frame: int) -> tuple[object, ...]:
        remaining = self.total_ticks - self.model.current_tick
        for _ in range(min(self.steps_per_frame, remaining)):
            self.model.step()
        return self.update_artists()


def main() -> int:
    args = parse_args()
    if args.interval <= 0:
        raise SystemExit("--interval debe ser mayor que cero")
    if args.steps_per_frame <= 0:
        raise SystemExit("--steps-per-frame debe ser mayor que cero")

    overrides: dict[str, object] = {}
    if args.layout is not None:
        overrides["layout"] = args.layout
    if args.seed is not None:
        overrides["seed"] = args.seed

    config = load_config(args.config, overrides=overrides)
    model = PollinationModel(config)
    viewer = LiveSimulation(model, steps_per_frame=args.steps_per_frame)

    if args.export_frames is not None:
        try:
            checkpoints = sorted({int(value) for value in args.frame_ticks.split(",")})
        except ValueError as error:
            raise SystemExit("--frame-ticks debe contener enteros separados por comas") from error
        if not checkpoints or checkpoints[0] < 0 or checkpoints[-1] > config["simulation_ticks"]:
            raise SystemExit(
                f"Los ticks de captura deben pertenecer a [0, {config['simulation_ticks']}]"
            )
        args.export_frames.mkdir(parents=True, exist_ok=True)
        for checkpoint in checkpoints:
            while model.current_tick < checkpoint:
                model.step()
            viewer.update_artists()
            viewer.figure.savefig(
                args.export_frames / f"animation_tick_{checkpoint:03d}.png",
                dpi=180,
                bbox_inches="tight",
                facecolor="white",
            )
        plt.close(viewer.figure)
        print(
            f"Capturas exportadas en {args.export_frames}: "
            + ", ".join(str(value) for value in checkpoints)
        )
        return 0

    if args.dry_run:
        for frame in range(3):
            viewer.advance(frame)
        plt.close(viewer.figure)
        print(
            "Visualización validada: "
            f"tick={model.current_tick}, layout={config['layout']}, seed={config['seed']}"
        )
        return 0

    frame_count = int(np.ceil(config["simulation_ticks"] / args.steps_per_frame))
    animation = FuncAnimation(
        viewer.figure,
        viewer.advance,
        frames=frame_count,
        interval=args.interval,
        repeat=False,
        blit=False,
        cache_frame_data=False,
    )
    viewer.animation = animation
    plt.show()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
