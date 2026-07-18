# Datos experimentales

Los CSV incluidos corresponden a ejecuciones reproducibles del modelo; pueden
regenerarse con los scripts del proyecto:

- `base_scenarios.csv`: 20 bloques de semillas comunes para cada uno de los cuatro diseños.
- `layout_pairwise_comparisons.csv`: seis contrastes pareados, IC 95 %, $d_z$ y ajuste BH.
- `lhs_samples.csv`: coordenadas LHS escaladas, con `sample_id`.
- `raw_results.csv`: una fila por ejecución y réplica, con semillas trazables.
- `aggregated_results.csv`: media, mediana, desviación estándar, coeficiente de variación e intervalo aproximado entre réplicas.
- `prcc_results.csv`: PRCC explícito, prueba t, p-values, ajuste Benjamini–Hochberg e intervalos de confianza.
- `prcc_stability.csv`: submuestreo repetido del PRCC para 64, 128, 256 y 500 configuraciones.
- `failed_runs.csv`: excepciones capturadas sin detener el lote.
- `interaction_bees_female_ratio.csv`: factorial entre abundancia de abejas y proporción femenina.
- `field_observations_template.csv`: contrato vacío para datos empíricos; no contiene observaciones inventadas.

Los valores simulados representan ejecuciones reales del código con parámetros
pedagógicos en unidades relativas; no constituyen una calibración empírica de
kiwi. El análisis de estabilidad reutiliza submuestras del LHS de 500 y no debe
describirse como LHS independientes.
