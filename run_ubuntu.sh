#!/usr/bin/env bash
set -Eeuo pipefail

# Ejecutar siempre desde la raíz del proyecto, incluso si se invoca desde otra carpeta.
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

MODE="${1:-single}"
LAYOUT="${2:-}"
VENV_PY="$PROJECT_DIR/.venv/bin/python"
VENV_CREATED=0

show_help() {
    cat <<'EOF'
Uso: ./run_ubuntu.sh [modo] [diseño]

Modos:
  setup        Instala o actualiza las dependencias.
  single       Ejecuta una simulación base. Es el modo predeterminado.
  gui          Abre la interfaz con parámetros y simulación en tiempo real.
  live         Abre una simulación animada en tiempo real.
  test         Ejecuta las pruebas automatizadas.
  base         Compara los cuatro diseños con semillas pareadas.
  sensitivity  Ejecuta LHS, PRCC y el diagnóstico de estabilidad.
  figures      Regenera figuras y tablas desde los CSV.
  all          Ejecuta pruebas, base, sensibilidad y figuras.
  help         Muestra esta ayuda.

Ejemplos:
  ./run_ubuntu.sh
  ./run_ubuntu.sh gui
  ./run_ubuntu.sh single checkerboard
  ./run_ubuntu.sh live strip
  ./run_ubuntu.sh test
  ./run_ubuntu.sh all
EOF
}

install_dependencies() {
    echo "[INFO] Instalando dependencias en .venv..."
    "$VENV_PY" -m pip install --upgrade pip
    "$VENV_PY" -m pip install -r requirements.txt
}

ensure_environment() {
    if [[ ! -x "$VENV_PY" ]]; then
        local python_bin=""
        if command -v python3 >/dev/null 2>&1; then
            python_bin="python3"
        elif command -v python >/dev/null 2>&1; then
            python_bin="python"
        else
            echo "[ERROR] No se encontró Python. Instale Python 3.11 o posterior." >&2
            exit 1
        fi

        "$python_bin" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' || {
            echo "[ERROR] El proyecto requiere Python 3.11 o posterior." >&2
            exit 1
        }

        echo "[INFO] Creando el entorno virtual .venv..."
        if ! "$python_bin" -m venv .venv; then
            echo "[ERROR] No se pudo crear .venv." >&2
            echo "En Ubuntu puede instalar el soporte con: sudo apt install python3-venv" >&2
            exit 1
        fi
        VENV_CREATED=1
    fi

    "$VENV_PY" -c 'import sys; print("[INFO] Python", sys.version.split()[0]); raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' || {
        echo "[ERROR] El entorno .venv usa una versión de Python anterior a 3.11." >&2
        exit 1
    }

    if [[ "$VENV_CREATED" -eq 1 ]]; then
        install_dependencies
    fi
}

run_single() {
    echo "[INFO] Ejecutando una simulación individual..."
    if [[ -n "$LAYOUT" ]]; then
        echo "[INFO] Diseño seleccionado: $LAYOUT"
        "$VENV_PY" -m src.run_single --config config/base_config.yaml --layout "$LAYOUT"
    else
        "$VENV_PY" -m src.run_single --config config/base_config.yaml
    fi
}

run_live() {
    echo "[INFO] Abriendo la simulación animada..."
    if [[ -n "$LAYOUT" ]]; then
        echo "[INFO] Diseño seleccionado: $LAYOUT"
        "$VENV_PY" scripts/show_live_simulation.py --layout "$LAYOUT"
    else
        "$VENV_PY" scripts/show_live_simulation.py
    fi
}

run_gui() {
    echo "[INFO] Abriendo la interfaz gráfica de simulación..."
    "$VENV_PY" scripts/simulation_interface.py
}

run_tests() {
    echo "[INFO] Ejecutando pruebas automatizadas..."
    "$VENV_PY" -m pytest -q
}

run_base() {
    echo "[INFO] Comparando los cuatro diseños espaciales..."
    "$VENV_PY" scripts/run_base_scenarios.py --replicates 20 --master-seed 2026
    "$VENV_PY" scripts/run_layout_analysis.py
}

run_sensitivity() {
    echo "[INFO] Ejecutando sensibilidad LHS y estabilidad PRCC..."
    echo "[INFO] Esta etapa puede tardar varios minutos."
    "$VENV_PY" scripts/run_sensitivity.py --samples 500 --replicates 3 --workers auto --layout strip --skip-interaction
    "$VENV_PY" scripts/run_prcc_stability.py --resamples 50
}

run_figures() {
    echo "[INFO] Regenerando figuras y tablas desde los CSV..."
    "$VENV_PY" scripts/generate_all_figures.py
}

case "$MODE" in
    help|-h|--help)
        show_help
        exit 0
        ;;
esac

ensure_environment

case "$MODE" in
    setup)
        install_dependencies
        ;;
    single)
        run_single
        ;;
    gui)
        run_gui
        ;;
    live)
        run_live
        ;;
    test)
        run_tests
        ;;
    base)
        run_base
        ;;
    sensitivity)
        run_sensitivity
        ;;
    figures)
        run_figures
        ;;
    all)
        echo "[INFO] Iniciando el flujo completo reproducible..."
        run_tests
        run_base
        run_sensitivity
        run_figures
        ;;
    *)
        echo "[ERROR] Modo desconocido: $MODE" >&2
        show_help >&2
        exit 2
        ;;
esac

echo
echo "[OK] Proceso finalizado."
