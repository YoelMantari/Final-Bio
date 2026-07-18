@echo off
setlocal EnableExtensions
chcp 65001 >nul

rem Ejecutar siempre desde la raíz del proyecto, incluso si se invoca desde otra carpeta.
cd /d "%~dp0"

set "MODE=%~1"
if "%MODE%"=="" set "MODE=single"
set "VENV_PY=%CD%\.venv\Scripts\python.exe"
set "VENV_CREATED=0"

if /I "%MODE%"=="help" goto :help
if /I "%MODE%"=="--help" goto :help
if /I "%MODE%"=="-h" goto :help

call :ensure_environment
if errorlevel 1 goto :failed

if /I "%MODE%"=="setup" goto :setup
if /I "%MODE%"=="single" goto :single
if /I "%MODE%"=="gui" goto :gui
if /I "%MODE%"=="live" goto :live
if /I "%MODE%"=="test" goto :test
if /I "%MODE%"=="base" goto :base
if /I "%MODE%"=="sensitivity" goto :sensitivity
if /I "%MODE%"=="figures" goto :figures
if /I "%MODE%"=="all" goto :all

echo [ERROR] Modo desconocido: %MODE%
echo.
goto :help_error

:ensure_environment
if exist "%VENV_PY%" goto :check_python

echo [INFO] Creando el entorno virtual .venv...
where py >nul 2>nul
if not errorlevel 1 (
    py -3 -m venv .venv
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo [ERROR] No se encontró Python. Instale Python 3.11 o posterior.
        exit /b 1
    )
    python -m venv .venv
)
if errorlevel 1 (
    echo [ERROR] No se pudo crear el entorno virtual.
    exit /b 1
)
set "VENV_CREATED=1"

:check_python
"%VENV_PY%" -c "import sys; ok=sys.version_info >= (3,11); print('[INFO] Python', sys.version.split()[0]); raise SystemExit(0 if ok else 1)"
if errorlevel 1 (
    echo [ERROR] El proyecto requiere Python 3.11 o posterior.
    exit /b 1
)

if "%VENV_CREATED%"=="1" call :install_dependencies
if errorlevel 1 exit /b 1
exit /b 0

:install_dependencies
echo [INFO] Instalando dependencias en .venv...
"%VENV_PY%" -m pip install --upgrade pip
if errorlevel 1 exit /b 1
"%VENV_PY%" -m pip install -r requirements.txt
exit /b %errorlevel%

:setup
call :install_dependencies
if errorlevel 1 goto :failed
echo [OK] Entorno preparado correctamente.
goto :success

:single
echo [INFO] Ejecutando una simulación individual...
if "%~2"=="" (
    "%VENV_PY%" -m src.run_single --config config/base_config.yaml
) else (
    echo [INFO] Diseño seleccionado: %~2
    "%VENV_PY%" -m src.run_single --config config/base_config.yaml --layout "%~2"
)
if errorlevel 1 goto :failed
goto :success

:live
echo [INFO] Abriendo la simulación animada...
if "%~2"=="" (
    "%VENV_PY%" scripts\show_live_simulation.py
) else (
    echo [INFO] Diseño seleccionado: %~2
    "%VENV_PY%" scripts\show_live_simulation.py --layout "%~2"
)
if errorlevel 1 goto :failed
goto :success

:gui
echo [INFO] Abriendo la interfaz gráfica de simulación...
"%VENV_PY%" scripts\simulation_interface.py
if errorlevel 1 goto :failed
goto :success

:test
echo [INFO] Ejecutando pruebas automatizadas...
"%VENV_PY%" -m pytest -q
if errorlevel 1 goto :failed
goto :success

:base
call :run_base
if errorlevel 1 goto :failed
goto :success

:run_base
echo [INFO] Comparando los cuatro diseños espaciales...
"%VENV_PY%" scripts\run_base_scenarios.py --replicates 20 --master-seed 2026
if errorlevel 1 exit /b 1
"%VENV_PY%" scripts\run_layout_analysis.py
exit /b %errorlevel%

:sensitivity
call :run_sensitivity
if errorlevel 1 goto :failed
goto :success

:run_sensitivity
echo [INFO] Ejecutando sensibilidad LHS y estabilidad PRCC...
echo [INFO] Esta etapa puede tardar varios minutos.
"%VENV_PY%" scripts\run_sensitivity.py --samples 500 --replicates 3 --workers auto --layout strip --skip-interaction
if errorlevel 1 exit /b 1
"%VENV_PY%" scripts\run_prcc_stability.py --resamples 50
exit /b %errorlevel%

:figures
call :run_figures
if errorlevel 1 goto :failed
goto :success

:run_figures
echo [INFO] Regenerando figuras y tablas desde los CSV...
"%VENV_PY%" scripts\generate_all_figures.py
exit /b %errorlevel%

:all
echo [INFO] Iniciando el flujo completo reproducible...
"%VENV_PY%" -m pytest -q
if errorlevel 1 goto :failed
call :run_base
if errorlevel 1 goto :failed
call :run_sensitivity
if errorlevel 1 goto :failed
call :run_figures
if errorlevel 1 goto :failed
goto :success

:help
call :print_help
goto :success

:help_error
call :print_help
exit /b 2

:print_help
echo Uso: run_windows.bat [modo] [diseno]
echo.
echo Modos:
echo   setup        Instala o actualiza las dependencias.
echo   single       Ejecuta una simulacion base. Es el modo predeterminado.
echo   gui          Abre la interfaz con parametros y simulacion en tiempo real.
echo   live         Abre una simulacion animada en tiempo real.
echo   test         Ejecuta las pruebas automatizadas.
echo   base         Compara los cuatro disenos con semillas pareadas.
echo   sensitivity  Ejecuta LHS, PRCC y el diagnostico de estabilidad.
echo   figures      Regenera figuras y tablas desde los CSV.
echo   all          Ejecuta pruebas, base, sensibilidad y figuras.
echo   help         Muestra esta ayuda.
echo.
echo Ejemplos:
echo   run_windows.bat
echo   run_windows.bat gui
echo   run_windows.bat single checkerboard
echo   run_windows.bat live strip
echo   run_windows.bat test
echo   run_windows.bat all
exit /b 0

:failed
echo.
echo [ERROR] La ejecución terminó con errores.
exit /b 1

:success
echo.
echo [OK] Proceso finalizado.
exit /b 0
