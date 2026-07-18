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
polen. Los valores predeterminados son pedagógicos, no una calibración empírica
del kiwi.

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
├── config/                 # escenario base y rangos LHS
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

Comparar los cuatro escenarios base:

```bash
python scripts/run_base_scenarios.py
```

Sensibilidad en modo evaluación (500 ejecuciones del diseño elegido):

```bash
python scripts/run_sensitivity.py --samples 500 --replicates 1 --workers auto --layout strip
```

Interfaz equivalente del módulo por lotes:

```bash
python -m src.run_batch --samples 500 --replicates 3 --layout strip --workers auto
```

El modo robusto promedia tres o cinco réplicas antes del PRCC. Reduce el ruido
estocástico a cambio de multiplicar el costo: `muestras × réplicas × diseños`.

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

El diseño no se codifica como número dentro del LHS. Se repite el experimento
por diseño cuando se quiere comparar configuraciones espaciales.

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
- `data/failed_runs.csv`
- `data/interaction_bees_female_ratio.csv`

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
- cuatro escenarios base y sus figuras: 8.601 s;
- 500 corridas LHS más 396 corridas factoriales, `--workers auto`: 134.533 s;
- regeneración completa de figuras y tablas: 6.249 s;
- 29 pruebas: 1.65 s.

Los tiempos dependen de CPU, número de procesos y carga del sistema. No deben
extrapolarse como si fueran garantía para otro equipo.

## Resultados de la ejecución incluida

Los CSV versionados con esta entrega corresponden a ejecuciones reales. Con
una réplica base por diseño, el porcentaje polinizado fue 62.08 % (`uniform`),
55.42 % (`checkerboard`), 65.00 % (`strip`) y 5.00 % (`cluster`). Esta
comparación describe solo las semillas registradas y no estima incertidumbre
entre réplicas de diseño.

En las 500 configuraciones LHS del diseño `strip`, los PRCC de mayor magnitud
fueron `female_proportion` (-0.796), `grooming_fraction` (-0.718),
`pollen_deposition_fraction` (+0.656) y `prob_move_base` (+0.560). Los
intervalos, p-valores ajustados y parámetros restantes están en
`data/prcc_results.csv`. Los diagramas de dispersión muestran saturación en
algunas relaciones, por lo que estos coeficientes deben interpretarse como
resúmenes monotónicos condicionales, no como efectos causales universales.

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
validación implementada es de lógica y reproducibilidad, no una validación
empírica del kiwi. PRCC supone relaciones aproximadamente monotónicas y no
captura por sí solo interacciones complejas; el mapa abejas–proporción femenina
y los diagramas de dispersión complementan su interpretación.
