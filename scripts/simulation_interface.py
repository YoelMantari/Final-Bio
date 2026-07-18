"""Interfaz gráfica para configurar y observar el modelo en tiempo real."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from tkinter import StringVar, Tk, TclError, messagebox, ttk

import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.colors import to_rgba
from matplotlib.figure import Figure

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import ConfigError, load_config  # noqa: E402
from src.model import PollinationModel  # noqa: E402


class SimulationInterface(Tk):
    """Ventana con controles a la izquierda y simulación a la derecha."""

    MALE_OPEN = to_rgba("#2878B5", 0.92)
    FEMALE_RECEPTIVE = to_rgba("#E76F51", 0.88)
    FEMALE_POLLINATED = to_rgba("#2A9D60", 0.98)
    FLOWER_CLOSED = to_rgba("#9AA0A6", 0.22)

    def __init__(self, config_path: str | Path = "config/base_config.yaml") -> None:
        super().__init__()
        self.config_path = Path(config_path)
        self.base_config = load_config(self.config_path)
        self.model: PollinationModel | None = None
        self.after_id: str | None = None
        self.interval_ms = 80
        self.steps_per_frame = 4

        self.title("Simulador de polinización basado en agentes")
        self.geometry("1380x820")
        self.minsize(1080, 680)
        self.protocol("WM_DELETE_WINDOW", self._close)
        self._configure_style()
        self._build_layout()
        self._draw_empty_state()

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        available = style.theme_names()
        if "vista" in available:
            style.theme_use("vista")
        elif "clam" in available:
            style.theme_use("clam")
        style.configure("Title.TLabel", font=("Segoe UI", 17, "bold"))
        style.configure("Subtitle.TLabel", font=("Segoe UI", 10))
        style.configure("Status.TLabel", font=("Segoe UI", 10, "bold"))
        style.configure("Primary.TButton", font=("Segoe UI", 11, "bold"), padding=(12, 10))

    def _build_layout(self) -> None:
        self.columnconfigure(0, weight=0)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        controls = ttk.Frame(self, padding=(18, 18, 16, 16), width=330)
        controls.grid(row=0, column=0, sticky="nsw")
        controls.grid_propagate(False)
        controls.columnconfigure(0, weight=1)

        ttk.Label(controls, text="Simulación", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            controls,
            text="Configura el escenario y observa cómo emerge la polinización.",
            style="Subtitle.TLabel",
            wraplength=290,
        ).grid(row=1, column=0, sticky="w", pady=(2, 14))

        self.start_button = ttk.Button(
            controls,
            text="Iniciar simulación",
            command=self.start_simulation,
            style="Primary.TButton",
        )
        self.start_button.grid(row=2, column=0, sticky="ew", pady=(0, 10))

        self.status_var = StringVar(value="Lista para iniciar")
        ttk.Label(
            controls,
            textvariable=self.status_var,
            style="Status.TLabel",
            wraplength=290,
        ).grid(row=3, column=0, sticky="w", pady=(0, 12))

        parameters = ttk.LabelFrame(controls, text="Parámetros", padding=(12, 10))
        parameters.grid(row=4, column=0, sticky="nsew")
        parameters.columnconfigure(1, weight=1)

        self.variables: dict[str, StringVar] = {}
        rows = [
            ("layout", "Diseño", str(self.base_config["layout"]), "choice"),
            ("total_flowers", "Flores", str(self.base_config["total_flowers"]), "int"),
            ("female_proportion", "Proporción femenina", str(self.base_config["female_proportion"]), "float"),
            ("n_bees", "Abejas", str(self.base_config["n_bees"]), "int"),
            ("simulation_ticks", "Ticks", str(self.base_config["simulation_ticks"]), "int"),
            ("seed", "Semilla", str(self.base_config["seed"]), "int"),
            ("pollen_removal_fraction", "Retirada", str(self.base_config["pollen_removal_fraction"]), "float"),
            ("pollen_deposition_fraction", "Depósito", str(self.base_config["pollen_deposition_fraction"]), "float"),
            ("grooming_fraction", "Acicalamiento", str(self.base_config["grooming_fraction"]), "float"),
            ("prob_move_base", "Movimiento basal", str(self.base_config["prob_move_base"]), "float"),
            ("interval_ms", "Intervalo (ms)", "80", "int"),
            ("steps_per_frame", "Ticks por cuadro", "4", "int"),
        ]

        for row_index, (key, label, value, kind) in enumerate(rows):
            ttk.Label(parameters, text=label).grid(
                row=row_index, column=0, sticky="w", padx=(0, 10), pady=3
            )
            variable = StringVar(value=value)
            self.variables[key] = variable
            if kind == "choice":
                widget = ttk.Combobox(
                    parameters,
                    textvariable=variable,
                    values=("uniform", "checkerboard", "strip", "cluster"),
                    state="readonly",
                    width=16,
                )
            else:
                widget = ttk.Entry(parameters, textvariable=variable, width=18)
            widget.grid(row=row_index, column=1, sticky="ew", pady=3)

        ttk.Label(
            controls,
            text="Los valores son pedagógicos y se expresan en unidades relativas.",
            style="Subtitle.TLabel",
            wraplength=290,
        ).grid(row=5, column=0, sticky="sw", pady=(12, 0))

        visual = ttk.Frame(self, padding=(0, 14, 14, 14))
        visual.grid(row=0, column=1, sticky="nsew")
        visual.columnconfigure(0, weight=1)
        visual.rowconfigure(0, weight=1)

        self.figure = Figure(figsize=(10.2, 7.2), dpi=100, constrained_layout=True)
        grid = self.figure.add_gridspec(1, 2, width_ratios=(1.45, 1.0))
        self.field_axis = self.figure.add_subplot(grid[0, 0])
        self.curve_axis = self.figure.add_subplot(grid[0, 1])
        self.canvas = FigureCanvasTkAgg(self.figure, master=visual)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")

    def _draw_empty_state(self) -> None:
        self.field_axis.clear()
        self.curve_axis.clear()
        for axis in (self.field_axis, self.curve_axis):
            axis.set_axis_off()
        self.field_axis.text(
            0.5, 0.5, "Configura los parámetros\ny presiona Iniciar simulación",
            transform=self.field_axis.transAxes, ha="center", va="center",
            fontsize=17, color="#4B5563",
        )
        self.curve_axis.text(
            0.5, 0.5, "La curva temporal aparecerá aquí",
            transform=self.curve_axis.transAxes, ha="center", va="center",
            fontsize=12, color="#6B7280",
        )
        self.canvas.draw_idle()

    def _parameter_values(self) -> tuple[dict[str, object], int, int]:
        try:
            overrides: dict[str, object] = {
                "layout": self.variables["layout"].get(),
                "total_flowers": int(self.variables["total_flowers"].get()),
                "female_proportion": float(self.variables["female_proportion"].get()),
                "n_bees": int(self.variables["n_bees"].get()),
                "simulation_ticks": int(self.variables["simulation_ticks"].get()),
                "seed": int(self.variables["seed"].get()),
                "pollen_removal_fraction": float(self.variables["pollen_removal_fraction"].get()),
                "pollen_deposition_fraction": float(self.variables["pollen_deposition_fraction"].get()),
                "grooming_fraction": float(self.variables["grooming_fraction"].get()),
                "prob_move_base": float(self.variables["prob_move_base"].get()),
            }
            interval = int(self.variables["interval_ms"].get())
            steps = int(self.variables["steps_per_frame"].get())
        except ValueError as error:
            raise ConfigError("Los parámetros numéricos deben contener números válidos") from error
        if interval <= 0:
            raise ConfigError("El intervalo debe ser mayor que cero")
        if steps <= 0:
            raise ConfigError("Los ticks por cuadro deben ser mayores que cero")
        return overrides, interval, steps

    def start_simulation(self) -> None:
        if self.after_id is not None:
            self.after_cancel(self.after_id)
            self.after_id = None
        try:
            overrides, self.interval_ms, self.steps_per_frame = self._parameter_values()
            config = load_config(self.config_path, overrides=overrides)
            self.model = PollinationModel(config)
        except (ValueError, FileNotFoundError) as error:
            messagebox.showerror("Parámetros inválidos", str(error), parent=self)
            self.status_var.set("Corrige los parámetros para continuar")
            return
        self._prepare_plot()
        self.start_button.configure(text="Reiniciar simulación")
        self.status_var.set("Simulación en ejecución")
        self.after_id = self.after(0, self._advance)

    @staticmethod
    def _offsets(flowers: list[object]) -> np.ndarray:
        offsets: list[tuple[float, float]] = []
        jitter = ((-0.18, -0.18), (0.18, -0.18), (-0.18, 0.18), (0.18, 0.18))
        for flower in flowers:
            dx, dy = jitter[int(flower.unique_id) % len(jitter)]
            x, y = flower.position
            offsets.append((x + dx, y + dy))
        return np.asarray(offsets, dtype=float).reshape((-1, 2))

    def _prepare_plot(self) -> None:
        assert self.model is not None
        config = self.model.config
        self.field_axis.clear()
        self.curve_axis.clear()
        self.field_axis.set_axis_on()
        self.curve_axis.set_axis_on()

        width = int(config["grid_width"])
        height = int(config["grid_height"])
        self.field_axis.set_title(f"Cultivo — diseño {config['layout']}")
        self.field_axis.set_xlim(-0.6, width - 0.4)
        self.field_axis.set_ylim(-0.6, height - 0.4)
        self.field_axis.set_aspect("equal", adjustable="box")
        self.field_axis.set_xlabel("X (celdas)")
        self.field_axis.set_ylabel("Y (celdas)")
        self.field_axis.set_xticks(range(width), minor=True)
        self.field_axis.set_yticks(range(height), minor=True)
        self.field_axis.grid(which="minor", color="#D9DDE1", linewidth=0.45, alpha=0.65)
        self.field_axis.tick_params(which="minor", bottom=False, left=False)

        self.curve_axis.set_title("Éxito de polinización")
        self.curve_axis.set_xlim(0, int(config["simulation_ticks"]))
        self.curve_axis.set_ylim(0, 100)
        self.curve_axis.set_xlabel("Tick")
        self.curve_axis.set_ylabel("Flores femeninas polinizadas (%)")
        self.curve_axis.grid(alpha=0.25)

        self.male_scatter = self.field_axis.scatter(
            *self._offsets(self.model.male_flowers).T, marker="^", s=38,
            label="Flor masculina", edgecolors="none",
        )
        self.female_scatter = self.field_axis.scatter(
            *self._offsets(self.model.female_flowers).T, marker="o", s=30,
            label="Flor femenina", edgecolors="none",
        )
        self.bee_scatter = self.field_axis.scatter(
            [], [], marker="X", s=70, c="#F4B942", edgecolors="#1F2933",
            linewidths=0.8, label="Abeja", zorder=5,
        )
        self.field_axis.legend(loc="upper left", framealpha=0.9)
        (self.success_line,) = self.curve_axis.plot([], [], color="#2A9D60", linewidth=2.3)
        self.status_text = self.curve_axis.text(
            0.03, 0.97, "", transform=self.curve_axis.transAxes, va="top", ha="left",
            bbox={"boxstyle": "round,pad=0.45", "facecolor": "white", "alpha": 0.9},
        )
        self._update_artists()

    def _update_artists(self) -> None:
        assert self.model is not None
        male_colors = [
            self.MALE_OPEN if flower.is_open else self.FLOWER_CLOSED
            for flower in self.model.male_flowers
        ]
        female_colors = [
            self.FEMALE_POLLINATED if flower.pollinated
            else self.FEMALE_RECEPTIVE if flower.is_receptive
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
            pollinated, percentage, visits = 0, 0.0, 0
        total_ticks = int(self.model.config["simulation_ticks"])
        self.status_text.set_text(
            f"Tick: {self.model.current_tick}/{total_ticks}\n"
            f"Polinizadas: {pollinated}/{len(self.model.female_flowers)}\n"
            f"Éxito: {percentage:.2f}%\nVisitas: {visits:,}"
        )
        self.status_var.set(
            f"Tick {self.model.current_tick}/{total_ticks} · Éxito {percentage:.2f}%"
        )
        self.canvas.draw_idle()

    def _advance(self) -> None:
        if self.model is None:
            return
        remaining = int(self.model.config["simulation_ticks"]) - self.model.current_tick
        for _ in range(min(self.steps_per_frame, remaining)):
            self.model.step()
        self._update_artists()
        if self.model.current_tick < int(self.model.config["simulation_ticks"]):
            self.after_id = self.after(self.interval_ms, self._advance)
        else:
            self.after_id = None
            success = float(self.model.get_final_metrics()["pollination_success_percentage"])
            self.status_var.set(f"Simulación finalizada · Éxito {success:.2f}%")
            self.start_button.configure(text="Iniciar de nuevo")

    def _close(self) -> None:
        if self.after_id is not None:
            self.after_cancel(self.after_id)
        self.destroy()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config/base_config.yaml")
    parser.add_argument("--dry-run", action="store_true", help="Valida sin abrir la ventana")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.dry_run:
        config = load_config(args.config)
        model = PollinationModel(config)
        model.run(3)
        print(
            "Interfaz validada: "
            f"layout={config['layout']}, tick={model.current_tick}, seed={config['seed']}"
        )
        return 0
    try:
        app = SimulationInterface(args.config)
        app.mainloop()
    except TclError as error:
        raise SystemExit(
            "No se pudo abrir la interfaz gráfica. En Ubuntu instale python3-tk "
            "y ejecute dentro de una sesión con escritorio."
        ) from error
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
