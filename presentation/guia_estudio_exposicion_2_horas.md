# Guía intensiva de estudio para la exposición — 2 horas

**Proyecto:** Modelo basado en agentes de polinización en un cultivo dioico  
**Estudiante:** Yoel Mantari Sairitupac  
**Universidad:** Universidad Nacional de Ingeniería  
**Curso:** Biología Computacional  
**Docente y encargado del curso:** JOSE LUIS SEGOVIA JUAREZ  
**Duración de la exposición:** 14 a 16 minutos, más preguntas

---

## 1. Cómo estudiar esta guía en dos horas

No intentes memorizar cada oración. Debes dominar la lógica del proyecto, las
cifras principales y los límites de lo que puedes afirmar.

| Tiempo | Actividad | Resultado esperado |
|---:|---|---|
| 0–10 min | Leer el resumen de un minuto y las cifras imprescindibles | Poder explicar el proyecto sin diapositivas |
| 10–30 min | Repasar polinización, cultivos dioicos y modelos basados en agentes | Comprender la teoría biológica y computacional |
| 30–50 min | Estudiar el funcionamiento del modelo y el código | Saber qué ocurre en cada tick |
| 50–75 min | Estudiar LHS, PRCC, réplicas y comparaciones pareadas | Defender el diseño experimental |
| 75–95 min | Memorizar e interpretar los resultados | Recordar cifras sin exagerar conclusiones |
| 95–110 min | Recorrer las 15 diapositivas y sus transiciones | Exponer con una historia conectada |
| 110–120 min | Practicar las preguntas difíciles | Responder con seguridad y honestidad |

### Regla de estudio

Cuando termines una sección, cierra el archivo e intenta explicarla con tus
propias palabras. Si puedes hacerlo sin leer, continúa. Si no puedes, vuelve a
leer únicamente las ideas que olvidaste.

---

## 2. Resumen del proyecto en un minuto

Este proyecto construye un modelo basado en agentes para estudiar la
polinización de un cultivo dioico simplificado. Las flores masculinas producen
polen, las flores femeninas lo reciben y las abejas lo transportan mediante
visitas sucesivas. El sistema se representa en una cuadrícula de 20 por 20
celdas con flores estacionarias y abejas móviles.

La pregunta principal es qué factores de la composición del cultivo, la
conducta de las abejas y la distribución espacial influyen más en el porcentaje
de flores femeninas que supera un umbral de polen.

Se realizaron tres experimentos: 1500 corridas de sensibilidad mediante 500
configuraciones LHS con tres réplicas; 80 corridas para comparar cuatro diseños
espaciales mediante 20 semillas comunes; y 396 corridas para estudiar la
interacción entre número de abejas y proporción femenina.

Los principales resultados fueron que la proporción femenina y el
acicalamiento presentaron asociaciones negativas fuertes, mientras que el
depósito y el movimiento tuvieron asociaciones positivas. El diseño con flores
masculinas concentradas fue claramente desfavorable. Aumentar abejas mejoró la
polinización hasta una zona de rendimientos decrecientes.

El modelo está verificado computacionalmente y es reproducible, pero todavía no
está calibrado ni validado con observaciones reales de campo. Por tanto, sus
resultados describen el sistema simulado y sirven para priorizar hipótesis, no
para emitir recomendaciones agronómicas.

---

## 3. Las cifras que debes memorizar

### Configuración base

- Cuadrícula: **20 × 20 celdas**.
- Flores: **400**.
- Proporción femenina: **0.60**.
- Abejas: **25**.
- Duración: **800 ticks**.
- Polen inicial masculino: **1000 unidades relativas**.
- Umbral femenino: **100 unidades relativas**.
- Semilla base: **2026**.
- Diseño base utilizado en sensibilidad: **franjas (`strip`)**.

### Diseño experimental

- Sensibilidad: **500 configuraciones × 3 réplicas = 1500 corridas**.
- Diseños espaciales: **4 diseños × 20 semillas = 80 corridas**.
- Factorial: **12 niveles de abejas × 11 proporciones femeninas × 3 réplicas = 396 corridas**.
- Total registrado: **1976 corridas**.
- Fallos observados: **0**.
- Pruebas automatizadas: **35 aprobadas**.

### Resultados espaciales

| Diseño | Media | IC 95 % |
|---|---:|---:|
| Uniforme | **63.52 %** | [61.89, 65.15] |
| Tablero | **60.19 %** | [57.84, 62.53] |
| Franjas | **62.13 %** | [60.43, 63.82] |
| Concentrado | **8.29 %** | [7.03, 9.55] |

La conclusión correcta es que el diseño concentrado fue claramente peor. No es
correcto afirmar que franjas fue universalmente el mejor.

### PRCC principales

| Parámetro | PRCC | Interpretación dentro del modelo |
|---|---:|---|
| Proporción femenina | **−0.799** | Más flores femeninas implica menos donantes masculinos |
| Acicalamiento | **−0.727** | Retira polen transferible del cuerpo de la abeja |
| Fracción de depósito | **+0.657** | Aumenta el polen entregado por visita femenina efectiva |
| Movimiento basal | **+0.586** | Favorece encuentros con nuevas flores |

Otros valores: abejas +0.256, total de flores +0.220, retirada −0.126 y flores
examinadas +0.024. El último fue cercano a cero y no significativo después del
ajuste.

### Interacción abejas–proporción femenina

- Con 5 abejas: **30.82 %** de media.
- Con 30 abejas: **64.22 %** de media.
- Entre 35 y 60 abejas: aproximadamente **65.07 % a 66.53 %**.
- Interpretación: existe una zona de rendimientos decrecientes dentro del modelo.

### Animación de la corrida base

- Tick 0: **0.00 %**.
- Tick 200: **17.50 %**.
- Tick 400: **53.33 %**, 128 de 240 flores femeninas.
- Tick 800: **62.08 %**, 149 de 240 flores femeninas.

---

## 4. Teoría biológica que debes conocer

### 4.1 ¿Qué es un cultivo dioico?

En una especie dioica, las estructuras reproductivas masculinas y femeninas se
encuentran en individuos separados. En el modelo, esto se simplifica como flores
masculinas donantes y flores femeninas receptoras distribuidas en el espacio.

La consecuencia central es que una flor femenina no puede polinizarse usando su
propio polen. Se necesita una secuencia:

```text
Flor masculina → abeja → flor femenina receptiva
```

### 4.2 Visita no significa polinización exitosa

Una abeja puede visitar una flor femenina y no depositar suficiente polen. Para
que una visita contribuya al resultado deben cumplirse varias condiciones:

1. La flor femenina debe estar abierta.
2. Debe encontrarse dentro de su periodo receptivo.
3. La abeja debe llevar polen transferible.
4. Debe depositar una fracción positiva de esa carga.
5. La acumulación debe alcanzar el umbral definido por el modelo.

Por eso el proyecto no usa simplemente el número de visitas como resultado
principal. Usa el porcentaje de flores femeninas que acumula suficiente polen.

### 4.3 Fenología

La fenología describe cuándo abre una flor y cuánto tiempo permanece abierta o
receptiva. El modelo asigna tiempos de apertura con variación estocástica:

- Media de apertura masculina: 150 ticks.
- Media de apertura femenina: 180 ticks.
- Desviación estándar: 40 ticks.
- Duración abierta y receptiva: 400 ticks.

Estos números son pedagógicos. No representan días o minutos reales porque los
ticks no han sido calibrados.

### 4.4 Compartimentos de polen

El modelo separa cuatro cantidades:

- Polen disponible en flores masculinas.
- Polen transferible sobre el cuerpo de las abejas.
- Polen retirado por acicalamiento, que deja de ser transferible.
- Polen acumulado en flores femeninas.

Esta separación permite verificar que el polen no aparezca ni desaparezca sin
una regla explícita.

### 4.5 Acicalamiento

El acicalamiento representa la fracción de polen corporal que la abeja retira y
que ya no puede depositarse. Por eso su PRCC es negativo: un acicalamiento mayor
reduce la reserva de polen transferible.

No significa que el acicalamiento sea biológicamente “malo” en todos los casos.
Significa que, bajo la regla específica implementada, reduce la cantidad que
puede llegar a las flores femeninas.

---

## 5. Teoría de modelos basados en agentes

### 5.1 Definición

Un modelo basado en agentes, o ABM, representa entidades individuales con
estado y reglas de comportamiento. Los agentes interactúan entre sí y con un
ambiente. El resultado global emerge de muchas acciones locales.

En este proyecto:

- Las **flores** son entidades estacionarias.
- Las **abejas** son agentes móviles.
- La **cuadrícula** es el ambiente.
- Un **tick** es un paso temporal abstracto.
- El **porcentaje polinizado** es una propiedad emergente.

### 5.2 ¿Por qué usar un ABM?

Porque la polinización depende de secuencias individuales y del espacio. Un
modelo agregado podría representar una tasa promedio, pero perdería:

- La posición de cada flor.
- La trayectoria de cada abeja.
- El orden de las visitas.
- La competencia por polen disponible.
- La heterogeneidad espacial.
- La fenología individual.

### 5.3 Emergencia

La emergencia ocurre cuando el resultado global no se asigna directamente,
sino que aparece al repetir reglas locales. El código nunca ordena “polinizar
62.08 % de las flores”. El porcentaje final aparece después de que las abejas
buscan, visitan, retiran, depositan, se acicalan y se mueven durante 800 ticks.

### 5.4 Estocasticidad

El modelo es estocástico porque algunas decisiones usan probabilidades:

- Tiempo de apertura.
- Distribución espacial en ciertos diseños.
- Orden de activación de las abejas.
- Selección ponderada de flores.
- Cambio de preferencia.
- Movimiento.

Una misma configuración puede producir resultados ligeramente diferentes si
cambia la semilla.

### 5.5 Reproducibilidad y semillas

Una semilla fija permite repetir la misma secuencia pseudoaleatoria. El proyecto
usa una semilla maestra y deriva semillas hijas mediante
`numpy.random.SeedSequence`. No comparte un único generador global entre
procesos.

Repetir configuración, semilla y versión del código debe reproducir el mismo
resultado. Diferentes réplicas usan semillas diferentes para medir la variación
estocástica.

### 5.6 Protocolo ODD

ODD significa **Overview, Design concepts and Details**. Es una estructura para
documentar modelos basados en agentes:

- **Overview:** propósito, entidades, escalas, procesos y calendario.
- **Design concepts:** emergencia, adaptación, percepción, interacción,
  estocasticidad y observación.
- **Details:** inicialización, entradas y submodelos.

Su utilidad es hacer que el modelo sea entendible, auditable y reproducible.

---

## 6. Funcionamiento exacto del modelo

### 6.1 Estado de una flor

Una flor conserva, entre otros datos:

- Identificador y posición.
- Sexo.
- Estado fenológico: botón, abierta o cerrada.
- Tick de apertura y duración.
- Polen disponible o recibido.
- Número de visitas.
- Indicador de haber superado el umbral.

Superar el umbral no cierra automáticamente la flor. El indicador de
polinización permanece verdadero, pero la flor puede continuar recibiendo
polen mientras siga abierta y receptiva.

### 6.2 Estado de una abeja

Una abeja conserva:

- Posición.
- Preferencia floral.
- Polen corporal transferible.
- Polen retirado por acicalamiento.
- Satisfacción e intentos fallidos.
- Número de visitas y distancia acumulada.
- Estado conductual: búsqueda, visita, acicalamiento, movimiento o inactividad.

### 6.3 Secuencia de cada tick

Debes poder decir esta secuencia sin mirar:

1. Se actualiza la fenología de las flores.
2. Se aleatoriza el orden de las abejas.
3. Cada abeja identifica flores candidatas.
4. Selecciona una candidata mediante pesos no negativos.
5. Si visita un macho, retira polen.
6. Si visita una hembra receptiva, deposita polen.
7. Se aplica el acicalamiento.
8. Se evalúan preferencia, satisfacción y movimiento.
9. Se calculan y almacenan las métricas.

Actualizar primero las flores hace que todas las abejas observen el mismo
estado fenológico al inicio del tick. Aleatorizar el orden evita privilegiar
siempre a la misma abeja.

### 6.4 Selección ponderada de flores

Para una flor candidata `j` se construye un peso:

```text
peso = preferencia × recurso × distancia
```

La probabilidad de elegirla es su peso dividido entre la suma de todos los
pesos. La preferencia favorece el sexo buscado; el recurso depende del polen
masculino o receptividad femenina; y la distancia modifica la accesibilidad.

Si todos los pesos son cero, la abeja no visita y puede aumentar su
insatisfacción o moverse.

### 6.5 Transferencia de polen

En forma conceptual:

```text
Retirada = fracción de retirada × polen disponible del macho
Depósito = fracción de depósito × polen corporal
Acicalamiento = fracción de acicalamiento × polen corporal restante
```

Cada flujo se limita por la cantidad disponible. Ninguna operación puede
retirar o depositar una cantidad negativa.

### 6.6 Salida principal

La salida es:

```text
100 × flores femeninas con polen recibido ≥ umbral
---------------------------------------------------
              número total de flores femeninas
```

El umbral es 100 unidades relativas en el escenario base. No representa todavía
un número validado de granos compatible con cuajado o calidad del fruto.

### 6.7 Balance de masa

El polen inicial debe ser aproximadamente igual a:

```text
polen restante en machos
+ polen corporal transferible
+ polen retirado por acicalamiento
+ polen recibido por hembras
```

El máximo error registrado fue aproximadamente `1.75 × 10⁻¹⁰` unidades
relativas, consistente con redondeo de punto flotante.

---

## 7. Diseños espaciales

### Uniforme

Distribuye los sexos de forma probabilística por toda la cuadrícula. Produce
mezcla global, pero no una alternancia perfecta.

### Tablero (`checkerboard`)

Alterna zonas o celdas con predominio masculino y femenino. Reduce grandes
separaciones entre donantes y receptoras.

### Franjas (`strip`)

Intercala franjas masculinas y femeninas. Es el diseño usado para el análisis
principal de sensibilidad.

### Grupo concentrado (`cluster`)

Agrupa los donantes masculinos en una región y deja la mayoría de receptoras en
el resto. Aumenta la separación espacial y fue el diseño claramente menos
eficiente bajo las reglas simuladas.

### Idea experimental

Los cuatro diseños mantienen aproximadamente igual cantidad total de flores y
proporción femenina. El propósito es cambiar la geometría sin confundirla con
la composición.

---

## 8. Diseño experimental y estadística

### 8.1 ¿Por qué se necesitan réplicas?

El modelo es estocástico. Una sola corrida puede ser alta o baja por azar. Las
réplicas permiten estimar la media y la variabilidad de una configuración.

En el LHS se usaron tres réplicas por configuración. El error estándar mediano
pasó de 1.56 puntos con dos réplicas a 1.54 con tres. La mejora mediana fue
pequeña, pero la tercera réplica ayudó a reducir la parte alta de la
incertidumbre.

### 8.2 Comparación pareada de diseños

Se aplicaron las mismas 20 semillas a cada uno de los cuatro diseños. Cada
semilla actúa como un bloque. Esto permite comparar, por ejemplo, uniforme y
concentrado bajo condiciones aleatorias equivalentes.

Ventaja del pareamiento: se analiza la diferencia dentro de cada bloque y se
reduce parte del ruido entre semillas.

Se reportan:

- Media e intervalo de confianza del 95 %.
- Diferencia pareada.
- Prueba `t` pareada.
- Tamaño de efecto `d_z`.
- Ajuste Benjamini–Hochberg para comparaciones múltiples.

### 8.3 Latin Hypercube Sampling

LHS es un método de muestreo que divide el rango de cada parámetro en estratos y
procura cubrir cada uno. Permite explorar un espacio multidimensional con menos
puntos que un diseño factorial completo.

Se variaron ocho parámetros:

1. Proporción femenina: 0.30–0.80.
2. Total de flores: 200–700.
3. Número de abejas: 5–60.
4. Movimiento basal: 0.05–0.90.
5. Flores examinadas por tick: 1–12.
6. Fracción de retirada: 0.10–0.80.
7. Fracción de depósito: 0.01–0.20.
8. Fracción de acicalamiento: 0.01–0.20.

Se generaron 500 configuraciones. Los parámetros enteros se redondearon solo
después de construir las muestras.

### 8.4 ¿Por qué no usar un factorial completo para ocho parámetros?

Porque el número de combinaciones crecería muy rápido. Incluso con solo diez
niveles por parámetro habría `10⁸` combinaciones. LHS ofrece una cobertura
estratificada mucho más viable.

### 8.5 PRCC

PRCC significa **Partial Rank Correlation Coefficient** o coeficiente de
correlación parcial por rangos.

Mide la dirección y magnitud de una relación monotónica entre un parámetro y la
salida, controlando estadísticamente los demás parámetros.

- Cerca de +1: asociación monotónica positiva fuerte.
- Cerca de −1: asociación monotónica negativa fuerte.
- Cerca de 0: asociación monotónica débil o ausente.

PRCC usa rangos, por lo que es menos sensible a escalas y valores extremos que
una correlación lineal común.

### 8.6 Lo que PRCC no demuestra

PRCC no demuestra causalidad biológica. Tampoco identifica bien relaciones
fuertemente no monotónicas, como una curva que primero aumenta y luego
disminuye. Sus resultados son condicionales a:

- Los rangos explorados.
- La estructura del modelo.
- La configuración espacial usada.
- La calidad de las réplicas.

### 8.7 Estabilidad del PRCC

Se tomaron 50 submuestras sin reemplazo para tamaños de 64, 128 y 256, y se
compararon con las 500 configuraciones completas.

Los cuatro PRCC dominantes conservaron signo y orden mediano. Esto indica
estabilidad interna. No significa que se ejecutaran nuevos LHS independientes;
se reutilizaron submuestras del mismo conjunto de 500.

### 8.8 Factorial abejas × proporción femenina

Se cruzaron:

- 12 niveles de abejas: 5, 10, ..., 60.
- 11 proporciones femeninas: 0.30, 0.35, ..., 0.80.
- 3 réplicas por combinación.

El total fue `12 × 11 × 3 = 396` corridas.

Este experimento complementa PRCC porque permite visualizar una interacción y
una posible saturación, no solo un coeficiente único.

---

## 9. Interpretación completa de los resultados

### 9.1 Dinámica temporal

La curva de la animación comienza en cero, crece con rapidez durante la fase de
mayor actividad y luego se aproxima a una meseta. La meseta aparece porque:

- Algunas flores dejan de estar receptivas.
- El polen masculino disponible disminuye.
- Parte del polen queda en el cuerpo o se pierde por acicalamiento.
- Las trayectorias no garantizan que todas las receptoras reciban suficiente.

### 9.2 Geometría

El diseño concentrado obtuvo 8.29 %, muy por debajo de los otros tres. La
interpretación mecanística es que separar espacialmente donantes y receptoras
dificulta las secuencias de visitas necesarias.

Uniforme tuvo la media numérica más alta, pero sus intervalos y comparaciones
con franjas no permiten declarar una superioridad universal. Diferencia
numérica no siempre significa diferencia concluyente.

### 9.3 Proporción femenina

El PRCC −0.799 no significa que las flores femeninas sean perjudiciales. El
porcentaje de éxito se calcula sobre las flores femeninas, pero aumentar su
proporción reduce simultáneamente el número relativo de donantes masculinos.
Cuando los donantes escasean, el polen disponible limita el sistema.

### 9.4 Acicalamiento

El PRCC −0.727 es coherente con la regla de masa: el polen acicalado deja de ser
transferible. Cuanto mayor es la fracción, menor carga queda disponible para
las visitas femeninas posteriores.

### 9.5 Depósito

El PRCC +0.657 indica que, dentro de los rangos probados, una mayor fracción de
depósito suele aumentar la probabilidad de que una flor femenina alcance el
umbral.

### 9.6 Movimiento

El PRCC +0.586 indica que el movimiento ayuda a encontrar recursos y conectar
zonas. Sin embargo, no debe interpretarse como que moverse indefinidamente
siempre sea mejor. El resultado corresponde al rango 0.05–0.90 y a las reglas
implementadas.

### 9.7 Número de abejas

Aumentar de 5 a 30 abejas produjo una mejora grande. Después, el beneficio fue
pequeño porque otros factores se convierten en limitantes: cantidad de polen,
proporción de donantes, receptividad y geometría.

La frase correcta es “rendimientos decrecientes dentro del modelo”, no “30
abejas es el número óptimo para un cultivo real”.

---

## 10. Procedencia de los datos

Todos los CSV de resultados fueron generados por ejecuciones del propio modelo.
No se descargaron datos de Kaggle, artículos ni bases de campo.

- `base_scenarios.csv`: cuatro diseños y 20 semillas.
- `raw_results.csv`: una fila por ejecución y réplica.
- `aggregated_results.csv`: resúmenes por configuración.
- `lhs_samples.csv`: configuraciones LHS.
- `prcc_results.csv`: coeficientes calculados desde las simulaciones.
- `prcc_stability.csv`: submuestras del LHS.
- `interaction_bees_female_ratio.csv`: factorial bidimensional.
- `layout_pairwise_comparisons.csv`: contrastes pareados.

La literatura se utilizó como referencia conceptual y metodológica. No se
copiaron sus datos ni resultados.

Los parámetros son pedagógicos y se expresan en unidades relativas. La plantilla
`field_observations_template.csv` está vacía deliberadamente porque todavía no
se dispone de observaciones empíricas.

---

## 11. Verificación, calibración y validación

Esta diferencia es una de las partes más importantes de la exposición.

### Verificación

Pregunta: **¿el código implementa correctamente las reglas definidas?**

Evidencia disponible:

- 35 pruebas automatizadas aprobadas.
- Balance de polen conservado.
- Ausencia de NaN en condiciones normales.
- Semillas y réplicas reproducibles.
- Casos límite sin machos, hembras o abejas.
- Resultados y fallos registrados.

### Calibración

Pregunta: **¿qué valores de parámetros hacen que el modelo se parezca a un
sistema real?**

Todavía falta asignar:

- Metros por celda.
- Minutos u horas por tick.
- Granos de polen reales.
- Tasas empíricas de retirada, depósito y acicalamiento.
- Fenología observada.

### Validación

Pregunta: **¿el modelo predice correctamente observaciones reales no utilizadas
para calibrarlo?**

Todavía falta comparar predicciones contra datos independientes de campo y
calcular MAE, RMSE, sesgo, correlaciones y `R²` predictivo.

### Frase para recordar

> El proyecto demuestra coherencia computacional y reproducibilidad, pero no
> validez biológica externa.

---

## 12. Qué puedes afirmar y qué no

### Sí puedes afirmar

- “Dentro del modelo, la proporción femenina fue el parámetro con mayor PRCC
  absoluto”.
- “El diseño concentrado fue claramente desfavorable bajo las reglas y rangos
  simulados”.
- “El ranking principal fue estable frente al submuestreo”.
- “Aumentar abejas mostró rendimientos decrecientes dentro del modelo”.
- “El código conserva el balance de polen y es reproducible”.

### No debes afirmar

- “Esta es la proporción óptima para el kiwi”.
- “30 abejas es la densidad recomendada”.
- “Franjas es siempre el mejor diseño”.
- “PRCC demuestra causalidad”.
- “El modelo ya está validado biológicamente”.
- “Los parámetros proceden de datos de campo”.

### Expresiones útiles

- “Dentro del modelo”.
- “Bajo los rangos explorados”.
- “En el sistema pedagógico simulado”.
- “Asociación condicional, no causalidad biológica”.
- “Resultado reproducible, pendiente de validación externa”.

---

## 13. Estructura del código

### Carpetas principales

```text
src/       lógica del modelo
config/    configuración y rangos
scripts/   ejecución de experimentos y visualización
data/      resultados CSV
figures/   gráficas generadas
tests/     pruebas automatizadas
report/    informes LaTeX
presentation/ presentación y guion
```

### Archivos importantes de `src/`

- `agents.py`: flores y abejas.
- `model.py`: ciclo general de la simulación.
- `layouts.py`: diseños espaciales.
- `metrics.py`: métricas y balance.
- `lhs_sampling.py`: muestreo LHS.
- `prcc.py`: análisis PRCC.
- `run_single.py`: una ejecución.
- `run_batch.py`: lotes y réplicas.
- `visualization.py`: figuras.
- `layout_analysis.py`: comparaciones pareadas.
- `stability.py`: estabilidad del PRCC.
- `field_validation.py`: interfaz para validación externa futura.

### Scripts y finalidad

- `show_live_simulation.py`: animación en tiempo real.
- `run_base_scenarios.py`: ejecuta cuatro geometrías.
- `run_sensitivity.py`: LHS, PRCC y factorial.
- `run_layout_analysis.py`: comparaciones espaciales pareadas.
- `run_prcc_stability.py`: submuestreo del PRCC.
- `generate_all_figures.py`: regenera figuras e imágenes del informe.
- `validate_field_data.py`: compara predicciones con datos reales cuando existan.

### Comando de demostración

Windows:

```powershell
.\run_windows.bat live strip
```

Ubuntu:

```bash
./run_ubuntu.sh live strip
```

---

## 14. Recorrido por las diapositivas

### Diapositiva 1 — Portada

**Idea:** presentar el problema y aclarar que es un sistema computacional
pedagógico.  
**Transición:** una visita no garantiza polinización.

### Diapositiva 2 — Decisiones locales

**Idea:** retirada, transporte, depósito y acicalamiento explican por qué no
basta contar visitas.  
**Transición:** convertir el problema biológico en una pregunta computacional.

### Diapositiva 3 — Pregunta

**Idea:** estudiar composición, conducta y geometría.  
**Transición:** necesitamos flores, abejas y ambiente.

### Diapositiva 4 — Modelo

**Idea:** cuadrícula 20 × 20, flores estacionarias, abejas móviles y ticks.  
**Transición:** mostrar cómo las reglas generan una dinámica real.

### Diapositiva 5 — Animación

**Idea:** los cuatro cuadros pertenecen a una misma corrida. Mostrar crecimiento
y meseta.  
**Transición:** pasar de una corrida a un diseño experimental.

### Diapositiva 6 — Experimentos

**Idea:** 1500 LHS, 80 espaciales y 396 factoriales.  
**Transición:** comenzar por la geometría, que es visualmente directa.

### Diapositiva 7 — Cuatro diseños

**Idea:** mantener composición y cambiar solamente el patrón espacial.  
**Transición:** observar qué ocurre después de 20 bloques.

### Diapositiva 8 — Comparación espacial

**Idea:** concentrado fue claramente peor; no declarar un ganador universal
entre los demás.  
**Transición:** analizar todos los parámetros simultáneamente.

### Diapositiva 9 — PRCC

**Idea:** proporción femenina y acicalamiento negativos; depósito y movimiento
positivos.  
**Transición:** comprobar estabilidad del ranking.

### Diapositiva 10 — Estabilidad

**Idea:** signo y orden estables; tercera réplica aporta mejora pequeña.  
**Transición:** estudiar una interacción no resumida completamente por PRCC.

### Diapositiva 11 — Abejas y proporción femenina

**Idea:** mejora hasta una zona de rendimientos decrecientes; muchas receptoras
pueden causar escasez de donantes.  
**Transición:** diferenciar resultados internos de validez biológica.

### Diapositiva 12 — Validez

**Idea:** verificación computacional sí; calibración y validación de campo no.  
**Transición:** responder la pregunta inicial sin exagerar.

### Diapositiva 13 — Conclusiones

**Idea:** importan composición, conducta y espacio.  
**Transición:** sintetizar utilidad y límite.

### Diapositiva 14 — Cierre

**Idea:** el modelo prioriza mecanismos; no reemplaza decisiones agronómicas.  
**Cierre:** agradecer y recibir preguntas.

### Diapositiva 15 — Referencias

Es una diapositiva de respaldo. Úsala si preguntan por ODD, LHS, PRCC o la base
metodológica.

---

## 15. Preguntas probables y respuestas naturales

### 1. ¿De dónde salió la data?

Los CSV fueron generados por ejecuciones reproducibles del propio modelo. La
bibliografía se usó como referencia metodológica, pero no se importaron datos o
resultados externos. Los parámetros actuales son pedagógicos.

### 2. ¿Por qué usar un modelo basado en agentes?

Porque necesito conservar individuos, posiciones, secuencias de visitas y
polen corporal. Esos detalles se perderían en un modelo puramente agregado.

### 3. ¿Por qué una cuadrícula 20 × 20?

Es una escala pedagógica que permite representar 400 posiciones con suficiente
heterogeneidad y un costo computacional manejable. No representa todavía una
parcela de dimensiones físicas.

### 4. ¿Por qué 400 flores, 25 abejas y 800 ticks?

Son valores base de demostración elegidos para producir una dinámica observable
y computacionalmente viable. No fueron estimados de campo y por eso se exploran
rangos amplios en el análisis de sensibilidad.

### 5. ¿Qué representa un tick?

Un paso temporal abstracto. Todavía no equivale a minutos u horas porque falta
calibración temporal.

### 6. ¿Qué representa una unidad de polen?

Una unidad relativa utilizada para conservar y transferir cantidad dentro del
modelo. No equivale aún a un grano de polen real.

### 7. ¿Por qué el umbral es 100?

Es un umbral pedagógico que permite definir una salida binaria por flor. Para
darle significado biológico habría que relacionarlo con granos compatibles,
cuajado y calidad del fruto.

### 8. ¿Por qué tres réplicas?

Porque el modelo es estocástico y una sola corrida no representa bien una
configuración. Tres réplicas ofrecen un compromiso entre precisión y costo. El
diagnóstico mostró una mejora mediana pequeña de la segunda a la tercera, pero
una reducción de la cola superior de variabilidad.

### 9. ¿Por qué 500 muestras LHS?

Porque permiten cubrir de forma estratificada ocho rangos sin ejecutar un
factorial enorme. Además, el diagnóstico mostró estabilidad del ranking
principal al aumentar el tamaño de submuestra.

### 10. ¿Por qué PRCC?

Porque se busca medir asociaciones monotónicas condicionadas cuando varios
parámetros cambian simultáneamente. El uso de rangos reduce dependencia de la
escala y de valores extremos.

### 11. ¿PRCC demuestra causalidad?

No. Mide asociación condicional dentro del modelo y los rangos explorados. La
causalidad biológica requeriría evidencia experimental y validación externa.

### 12. ¿Por qué la proporción femenina es negativa?

Porque aumentar la proporción femenina reduce simultáneamente la fracción de
donantes masculinos. Con menos donantes, el polen disponible se vuelve
limitante.

### 13. ¿Por qué el acicalamiento es negativo?

Porque la regla implementada convierte parte del polen corporal en no
transferible, reduciendo lo que puede depositarse después.

### 14. ¿Por qué el movimiento es positivo?

Porque ayuda a las abejas a encontrar nuevas flores y conectar regiones. La
conclusión está limitada al rango y estrategia simulados.

### 15. ¿Cuál fue el mejor diseño?

No declararía un mejor diseño universal. El concentrado fue claramente el peor.
Uniforme tuvo la media más alta, pero no se separó de franjas de forma
concluyente.

### 16. ¿Por qué el concentrado funcionó tan mal?

Porque separó a los donantes de muchas receptoras. Las abejas tuvieron más
dificultad para completar secuencias efectivas macho–hembra.

### 17. ¿30 abejas es el número óptimo?

No. A partir de aproximadamente 35 la mejora fue pequeña dentro del modelo,
pero no existe una equivalencia calibrada entre agentes y abejas reales por
área.

### 18. ¿El modelo está validado?

Está verificado computacionalmente, pero todavía no calibrado ni validado con
observaciones independientes de campo.

### 19. ¿Qué demuestran las 35 pruebas?

Que el código respeta reglas y propiedades definidas: estados, transferencia,
reproducibilidad, diseños, balance y casos límite. No demuestran que el cultivo
real se comporte igual.

### 20. ¿Por qué es importante el balance de masa?

Porque detecta errores en retirada, depósito o acicalamiento. Si el polen
aparece o desaparece sin explicación, las conclusiones mecanísticas no serían
confiables.

### 21. ¿Qué datos reales necesitarías?

Fenología por sexo, distancias físicas, densidad floral, abundancia de abejas,
secuencias de visita, retirada y depósito por visita, acicalamiento, polen
compatible recibido, cuajado y calidad del fruto.

### 22. ¿Cómo validarías el modelo?

Primero calibraría parámetros con una parte de los datos. Después reservaría
observaciones independientes y compararía predicciones usando MAE, RMSE, sesgo,
correlaciones y `R²` predictivo.

### 23. ¿Qué limitaciones tiene?

No incluye clima, plaguicidas, múltiples especies, memoria espacial avanzada,
geometría real, costos agronómicos ni rendimiento del fruto. Las escalas son
abstractas y los parámetros son pedagógicos.

### 24. ¿Qué mejorarías primero?

Calibraría espacio, tiempo, fenología y transferencia con datos reales. Luego
incorporaría geometría georreferenciada, clima, varias especies y validación
predictiva independiente.

### 25. ¿Cuál es el aporte científico del proyecto si no está validado?

Integra mecanismos en un sistema reproducible, conserva masa, separa
experimentos y cuantifica sensibilidad. Sirve para identificar hipótesis y
mediciones prioritarias antes de un estudio de campo más costoso.

### 26. ¿Qué ocurre si no hay flores masculinas?

No existe una fuente de polen, por lo que las flores femeninas no pueden superar
el umbral mediante la ruta normal. Es un caso límite probado por el código.

### 27. ¿Qué ocurre si no hay abejas?

No hay transporte entre donantes y receptoras; por tanto, el éxito debe
permanecer en cero bajo las reglas actuales.

### 28. ¿Por qué no usar solo una regresión lineal?

Porque hay parámetros en escalas distintas, relaciones no necesariamente
lineales y necesidad de controlar los demás factores. PRCC trabaja con rangos,
aunque debe complementarse con gráficos cuando hay saturación o no
monotonicidad.

### 29. ¿Qué significa un intervalo de confianza del 95 %?

Es un intervalo de incertidumbre asociado al procedimiento de estimación. No
significa que el 95 % de las corridas individuales deba caer dentro de él.

### 30. ¿Por qué ajustar los valores `p`?

Porque al realizar varias comparaciones aumenta la probabilidad de falsos
positivos. El ajuste Benjamini–Hochberg controla la tasa esperada de falsos
descubrimientos.

---

## 16. Glosario rápido

- **ABM:** modelo basado en agentes.
- **Agente:** entidad individual con estado y reglas.
- **Tick:** paso temporal abstracto.
- **Fenología:** calendario de apertura y receptividad.
- **Dioico:** sexos reproductivos en individuos separados.
- **Donante:** flor masculina que aporta polen.
- **Receptora:** flor femenina que puede recibir polen.
- **Emergencia:** resultado global producido por interacciones locales.
- **Semilla:** valor que hace reproducible la aleatoriedad pseudoaleatoria.
- **Réplica:** repetición independiente de una configuración.
- **LHS:** muestreo estratificado de un espacio de parámetros.
- **PRCC:** correlación parcial por rangos.
- **IC 95 %:** intervalo de confianza del 95 %.
- **`d_z`:** tamaño de efecto para diferencias pareadas.
- **Benjamini–Hochberg:** ajuste por comparaciones múltiples.
- **Calibración:** estimación de parámetros usando datos reales.
- **Validación:** evaluación predictiva contra datos independientes.
- **Verificación:** comprobación de que el código cumple su especificación.
- **Monotónico:** que tiende a aumentar o disminuir consistentemente.
- **Rendimientos decrecientes:** cada incremento adicional produce una mejora
  menor.

---

## 17. Miniensayo final de cinco minutos

Sin mirar las respuestas, contesta en voz alta:

1. ¿Cuál es la pregunta de investigación?
2. ¿Por qué una visita no garantiza polinización?
3. ¿Qué ocurre en cada tick?
4. ¿Cuántas corridas se ejecutaron y cómo se distribuyen?
5. ¿Qué es LHS?
6. ¿Qué mide PRCC?
7. ¿Cuáles son los cuatro PRCC principales?
8. ¿Qué ocurrió con el diseño concentrado?
9. ¿Qué significa la meseta al aumentar abejas?
10. ¿El modelo está validado biológicamente?
11. ¿De dónde provienen los datos?
12. ¿Cuál sería el siguiente paso científico?

Si respondes cada pregunta en 20–30 segundos, estás preparado para la defensa.

---

## 18. Tarjeta mental de emergencia

Si durante la exposición te quedas en blanco, recuerda esta secuencia:

```text
Problema:
una visita no garantiza depósito suficiente.

Modelo:
flores + abejas + cuadrícula + ticks.

Experimentos:
1500 LHS + 80 diseños + 396 factoriales.

Resultados:
composición + conducta + espacio importan.

Límite:
verificado y reproducible, todavía no validado en campo.
```

### Frase final recomendada

> El modelo no reemplaza un experimento agronómico; identifica qué mecanismos
> conviene medir y estudiar primero mediante un sistema reproducible.

