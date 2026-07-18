# Modelo basado en agentes de polinización en un cultivo dioico

> **Terminología estadística.** El nombre correcto es **Partial Rank
> Correlation Coefficient (PRCC)**. PRCC mide la relación monotónica entre un
> parámetro y una salida después de controlar estadísticamente el efecto de los
> demás parámetros. No demuestra causalidad y puede resumir mal relaciones en
> U o con saturación fuerte; por eso este proyecto genera también diagramas de
> dispersión.

Proyecto universitario reproducible para estudiar cómo la distribución
espacial de flores y el comportamiento estocástico de abejas afectan el
porcentaje de flores femeninas adecuadamente polinizadas. Se trata de una
implementación académica independiente, inspirada metodológicamente en
Broussard et al. (2022), sin reutilizar su código, datos, resultados o figuras.

## Pregunta de investigación

¿Cuáles son los parámetros del cultivo y del comportamiento de las abejas que
tienen mayor influencia sobre el porcentaje de flores femeninas adecuadamente
polinizadas?

La salida central es `pollination_success_percentage`: porcentaje de flores
femeninas que reciben al menos `pollination_threshold` unidades relativas de
polen. `pollination_success_defined` distingue los casos sin flores femeninas
del valor numérico auxiliar 0. Los valores predeterminados son pedagógicos, no
una calibración empírica del kiwi.

## Decisiones y supuestos

- Motor ABM propio, pequeño y auditable; no depende de Mesa.
- Cuadrícula bidimensional con vecindad de Moore, bordes cerrados por defecto y
  opción toroidal.
- Flores estacionarias (`BUD`, `OPEN`, `CLOSED`) y etiqueta lógica de
  polinización que no cierra prematuramente la flor.
- Abejas móviles (`SEARCHING`, `VISITING`, `GROOMING`, `MOVING`, `INACTIVE`)
  con elección ponderada, cambio probabilístico de preferencia, movimiento y
  acicalamiento.
- El polen se expresa en unidades relativas y se conserva entre flores
  masculinas, cuerpos, polen acicalado y flores femeninas, salvo tolerancia de
  punto flotante.
- Las flores se actualizan antes que las abejas; el orden de activación de las
  abejas se aleatoriza en cada tick.
- Los diseños `uniform`, `checkerboard`, `strip` y `cluster` mantienen la
  proporción sexual global solicitada tanto como permite el redondeo entero.
- Los ocho parámetros continuos/discretos se muestrean con Latin Hypercube
  Sampling; el diseño espacial se trata como escenario separado.

## Estructura

```text
.
├── config/                 # escenario base, rangos LHS y procedencia de parámetros
├── data/                   # CSV generados y registro de fallos
├── figures/                # figuras científicas de 300 dpi
├── report/                 # dos informes LaTeX, BibTeX y tablas
│   └── images/             # imágenes consumidas por los informes
├── scripts/                # escenarios, sensibilidad y figuras
├── src/                    # agentes, modelo, estadística y CLI
├── tests/                  # verificación automática
├── requirements.txt
└── pyproject.toml
```

## Instalación

Se requiere Python 3.11 o posterior. Las versiones fijadas en
`requirements.txt` son las utilizadas para verificar este repositorio.

```bash
python -m venv .venv
```

En Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

En Linux o macOS:

```bash
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Ejecución rápida

### Lanzadores para Windows y Ubuntu

El repositorio incluye lanzadores que se ubican automáticamente en la raíz,
crean `.venv` cuando todavía no existe, comprueban que Python sea 3.11 o
posterior e instalan las dependencias en la primera ejecución.

En Windows, desde `cmd` o PowerShell:

```bat
run_windows.bat
run_windows.bat gui
run_windows.bat live strip
run_windows.bat single checkerboard
run_windows.bat test
run_windows.bat all
```

En Ubuntu:

```bash
chmod +x run_ubuntu.sh
./run_ubuntu.sh
./run_ubuntu.sh gui
./run_ubuntu.sh live strip
./run_ubuntu.sh single checkerboard
./run_ubuntu.sh test
./run_ubuntu.sh all
```

Sin argumentos se ejecuta una simulación base. Los modos disponibles son
`setup`, `single`, `gui`, `live`, `test`, `base`, `sensitivity`, `figures`, `all` y `help`.
El modo `all` reproduce las pruebas, la comparación espacial, el análisis LHS
y PRCC, y finalmente las figuras; puede tardar varios minutos.

La animación también se puede abrir directamente con Python:

```bash
python scripts/show_live_simulation.py --layout strip
```

La ventana actualiza la posición de las abejas, el estado de las flores, el
porcentaje de polinización y las visitas acumuladas. Use `--interval` para la
velocidad visual y `--steps-per-frame` para los ticks ejecutados por cuadro.

### Interfaz gráfica con parámetros

La interfaz completa coloca los controles en el panel izquierdo y la
simulación con su curva temporal en el panel derecho:

```powershell
.\run_windows.bat gui
```

En Ubuntu con entorno de escritorio:

```bash
./run_ubuntu.sh gui
```

Permite modificar diseño espacial, cantidad de flores, proporción femenina,
abejas, ticks, semilla y las fracciones de retirada, depósito, acicalamiento y
movimiento antes de iniciar o reiniciar la ejecución. En Ubuntu puede ser
necesario instalar Tk con `sudo apt install python3-tk`.

### Secuencia representativa de la animación

Las siguientes capturas pertenecen a la misma corrida base (`strip`, semilla
2026). Se seleccionan únicamente el inicio, dos momentos intermedios y el final.

| Inicio: tick 0 | Intermedio: tick 200 |
|---|---|
| ![Estado inicial de la animación](report/images/animation_tick_000.png) | ![Animación en el tick 200](report/images/animation_tick_200.png) |

| Intermedio: tick 400 | Final: tick 800 |
|---|---|
| ![Animación en el tick 400](report/images/animation_tick_400.png) | ![Estado final de la animación](report/images/animation_tick_800.png) |

En la ventana, los triángulos representan flores masculinas, los círculos
representan flores femeninas y las cruces amarillas representan abejas. Las
flores femeninas verdes ya superaron el umbral pedagógico de polen.

Ejecutar las pruebas:

```bash
pytest -q
```

Una simulación con el YAML base:

```bash
python -m src.run_single --config config/base_config.yaml
```

Cambiar el diseño sin editar el YAML:

```bash
python -m src.run_single --config config/base_config.yaml --layout checkerboard
```

Comparar los cuatro escenarios base mediante 20 bloques de semillas comunes:

```bash
python scripts/run_base_scenarios.py --replicates 20 --master-seed 2026
python scripts/run_layout_analysis.py
```

Sensibilidad robusta (500 configuraciones, tres réplicas por configuración):

```bash
python scripts/run_sensitivity.py --samples 500 --replicates 3 --workers auto --layout strip --skip-interaction
python scripts/run_prcc_stability.py --resamples 50
```

Interfaz equivalente del módulo por lotes:

```bash
python -m src.run_batch --samples 500 --replicates 3 --layout strip --workers auto
```

El modo robusto promedia tres o cinco réplicas antes del PRCC. Reduce el ruido
estocástico a cambio de multiplicar el costo: `muestras × réplicas × diseños`.
El análisis de estabilidad repite submuestras sin reemplazo de 64, 128 y 256
filas del LHS de 500; diagnostica sensibilidad al tamaño muestral, pero no
equivale a nuevos LHS independientes.

Validar contra observaciones de campo, una vez disponibles datos reales:

```bash
python scripts/validate_field_data.py --observations datos_campo.csv --simulations predicciones.csv
```

El formato está en `data/field_observations_template.csv`. El script rechaza
una plantilla vacía y nunca crea observaciones sintéticas para presentarlas
como validación. Calcula MAE, RMSE, sesgo, correlaciones y $R^2$ predictivo.

Generar o regenerar todas las figuras a partir de los CSV existentes:

```bash
python scripts/generate_all_figures.py
```

## Escenario base

`config/base_config.yaml` define una cuadrícula 20×20, 400 flores, proporción
femenina 0.60, 25 abejas, diseño `strip`, 800 ticks y semilla maestra 2026.
Incluye apertura escalonada, ventanas receptivas, fracciones de retirada,
depósito y acicalamiento, movimiento, preferencia y umbral de polinización.
Todos son valores de demostración modificables.

## Diseños espaciales

- `uniform`: mezcla probabilística global.
- `checkerboard`: alternancia espacial de predominio sexual.
- `strip`: franjas masculinas intercaladas con zonas femeninas.
- `cluster`: donantes masculinos concentrados en una región.

El diseño no se codifica como número dentro del LHS. Para comparar geometrías,
las mismas 20 semillas hijas se aplican a cada diseño: cada semilla constituye
un bloque de números aleatorios comunes. Las seis diferencias pareadas se
informan con IC 95 %, tamaño de efecto $d_z$ y ajuste Benjamini--Hochberg.

## LHS, réplicas y semillas

`config/parameter_ranges.yaml` contiene ocho intervalos: proporción femenina,
total de flores, abejas, movilidad, flores examinadas, retirada, depósito y
acicalamiento. Los parámetros enteros se redondean después de escalar el
hipercubo unitario.

Cada ejecución registra `master_seed`, `sample_id`, `replicate_id`, `run_seed`
y `layout`. Las semillas hijas se derivan de `numpy.random.SeedSequence`; no se
comparte un generador global entre procesos. Repetir configuración, semillas y
versiones produce el mismo resultado.

## PRCC

El cálculo implementado en `src/prcc.py` es explícito:

1. transforma parámetros y salida a rangos;
2. para cada parámetro, ajusta sus rangos contra los rangos restantes;
3. ajusta la salida contra esos mismos rangos restantes;
4. correlaciona con Pearson ambos vectores residuales;
5. calcula signo, magnitud, estadístico *t*, grados de libertad, *p*, corrección
   Benjamini-Hochberg e intervalo de confianza;
6. ordena por valor absoluto.

Un PRCC próximo a +1 o -1 indica asociación monotónica residual fuerte; uno
próximo a cero indica poca asociación después del control multivariable. Un
*p*-value pequeño no implica importancia biológica. La prueba sintética usa
`Y = 3 X1 - 2 X2 + ruido` para comprobar signo y variable irrelevante.

## Archivos de salida

Las ejecuciones producen, según el comando:

- `data/base_scenarios.csv`
- `data/lhs_samples.csv`
- `data/raw_results.csv`
- `data/aggregated_results.csv`
- `data/prcc_results.csv`
- `data/prcc_stability.csv`
- `data/failed_runs.csv`
- `data/interaction_bees_female_ratio.csv`
- `data/layout_pairwise_comparisons.csv`

No se descartan silenciosamente las simulaciones fallidas. Cada error queda en
`failed_runs.csv`; PRCC se calcula sobre las configuraciones válidas agregadas.

## Informes

Los manuscritos están en:

- `report/informe_academico.tex`: informe propio con protocolo ODD.
- `report/informe_inspirado_paper.tex`: estructura metodológica inspirada en
  el preprint de referencia, con contenido independiente.

Compilación sugerida desde `report/`:

```bash
pdflatex informe_academico.tex
bibtex informe_academico
pdflatex informe_academico.tex
pdflatex informe_academico.tex

pdflatex informe_inspirado_paper.tex
bibtex informe_inspirado_paper
pdflatex informe_inspirado_paper.tex
pdflatex informe_inspirado_paper.tex
```

La macro `\safeimage` sustituye cualquier figura ausente por un recuadro con
archivo esperado, datos, símbolos y mensaje científico; por ello ambos
documentos compilan aun antes de generar todas las imágenes.

## Tiempo medido

Medición realizada el 18 de julio de 2026 en Windows, Python 3.13.1 y 12
procesadores lógicos:

- una corrida base por CLI: 0.909 s;
- 80 corridas base pareadas (20 por diseño): 64.308 s;
- 1,500 corridas LHS (500 configuraciones × 3 réplicas),
  `--workers auto`: 218.127 s;
- regeneración completa de figuras y tablas: aproximadamente 6.8 s;
- 35 pruebas: 1.70 s.

Los tiempos dependen de CPU, número de procesos y carga del sistema. No deben
extrapolarse como si fueran garantía para otro equipo.

## Resultados de la ejecución incluida

Los CSV versionados con esta entrega corresponden a ejecuciones reales. En 20
bloques pareados por diseño, la media (IC 95 %) fue 63.52 % [61.89, 65.15] en
`uniform`, 60.19 % [57.84, 62.53] en `checkerboard`, 62.13 % [60.43, 63.82]
en `strip` y 8.29 % [7.03, 9.55] en `cluster`. El diseño concentrado fue peor
en los tres contrastes ajustados. `uniform` superó a `checkerboard` por 3.33
puntos [1.03, 5.64]; `uniform`--`strip` y `strip`--`checkerboard` no fueron
significativos tras el ajuste. Esto evita convertir el orden de medias en una
afirmación de superioridad general.

En las 500 configuraciones LHS del diseño `strip`, cada una promediada sobre
tres réplicas, los PRCC de mayor magnitud fueron `female_proportion` (-0.799),
`grooming_fraction` (-0.727), `pollen_deposition_fraction` (+0.657) y
`prob_move_base` (+0.586). Los
intervalos, p-valores ajustados y parámetros restantes están en
`data/prcc_results.csv`. Los diagramas de dispersión muestran saturación en
algunas relaciones, por lo que estos coeficientes deben interpretarse como
resúmenes monotónicos condicionales, no como efectos causales universales.
Las submuestras repetidas conservaron el signo y el orden de estos cuatro
parámetros; la dispersión se estrechó al aumentar el tamaño.

Las 396 corridas del experimento bidimensional muestran rendimientos medios
crecientes al pasar de 5 a aproximadamente 30--40 abejas, seguidos de una zona
de beneficios menores bajo esta configuración. El patrón completo, incluidas
las tres réplicas por celda, está en `data/interaction_bees_female_ratio.csv`.

## Solución de problemas

- **`ModuleNotFoundError`**: active el entorno y ejecute desde la raíz del
  repositorio; reinstale con `pip install -r requirements.txt`.
- **PowerShell bloquea la activación**: use temporalmente
  `Set-ExecutionPolicy -Scope Process Bypass` o invoque directamente
  `.venv\Scripts\python.exe`.
- **Procesos no arrancan en Windows**: use `--workers 1` para diagnóstico. La
  CLI ya protege la entrada con `if __name__ == "__main__"`.
- **PRCC con NaN o matriz singular**: revise `failed_runs.csv`, aumente el
  número de muestras y compruebe que ningún parámetro o salida sea constante.
- **LaTeX no encuentra imágenes**: no impide compilar; `\safeimage` mostrará
  el marcador. Ejecute después `generate_all_figures.py`.
- **Resultados distintos**: compruebe semilla, YAML, versiones y que no se
  hayan editado los CSV entre etapas.

## Alcance y limitaciones

El modelo representa una especie de abeja, dos sexos florales, fenología
simplificada y polen relativo. No incorpora clima dinámico, pesticidas,
enfermedades, aprendizaje, geolocalización ni rendimiento económico. La
validación ejecutada es de lógica, conservación, reproducibilidad y estabilidad
estadística, no una validación empírica del kiwi. El archivo
`config/parameter_provenance.yaml` registra unidades, condición pedagógica y
mediciones que faltan para calibrar. La interfaz de validación de campo está
implementada, pero su tabla queda vacía deliberadamente hasta recibir datos
independientes. PRCC supone relaciones aproximadamente monotónicas y no
captura por sí solo interacciones complejas; el mapa abejas–proporción femenina
y los diagramas de dispersión complementan su interpretación.
