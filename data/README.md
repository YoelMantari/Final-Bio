# Datos experimentales

Este directorio no incluye resultados prefabricados. Los CSV se crean al ejecutar el modelo:

- `base_scenarios.csv`: ejecuciones de los cuatro diseños espaciales.
- `lhs_samples.csv`: coordenadas LHS escaladas, con `sample_id`.
- `raw_results.csv`: una fila por ejecución y réplica, con semillas trazables.
- `aggregated_results.csv`: media, mediana, desviación estándar, coeficiente de variación e intervalo aproximado entre réplicas.
- `prcc_results.csv`: PRCC explícito, prueba t, p-values, ajuste Benjamini–Hochberg e intervalos de confianza.
- `failed_runs.csv`: excepciones capturadas sin detener el lote.
- `interaction_bees_female_ratio.csv`: factorial entre abundancia de abejas y proporción femenina.

Los valores representan ejecuciones reales del modelo con parámetros pedagógicos en unidades relativas; no constituyen una calibración empírica de kiwi.

