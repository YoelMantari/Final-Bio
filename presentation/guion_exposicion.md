# Guion de exposición

**Proyecto:** Modelo basado en agentes de polinización en un cultivo dioico  
**Expositor:** Yoel Mantari Sairitupac  
**Universidad:** Universidad Nacional de Ingeniería  
**Curso:** Biología Computacional  
**Docente y encargado del curso:** JOSE LUIS SEGOVIA JUAREZ  
**Duración sugerida:** 14 a 16 minutos, más preguntas

Este guion está escrito para sonar natural. Conviene ensayarlo varias veces y
conservar las ideas, las cifras y las transiciones, sin intentar memorizar cada
palabra de manera rígida.

## Diapositiva 1. Portada

**Tiempo aproximado:** 40 segundos

Buenos días. Mi nombre es Yoel Mantari Sairitupac, de la Universidad Nacional
de Ingeniería, y en esta exposición presentaré mi proyecto del curso de
Biología Computacional.

El trabajo consiste en un modelo basado en agentes para estudiar la
polinización de un cultivo dioico. En un cultivo dioico, las flores masculinas
y femeninas están separadas, de modo que el éxito depende de que un
polinizador transporte polen desde una flor donante hasta una flor receptora.

Mi objetivo no fue reproducir exactamente un cultivo real, sino construir un
sistema computacional transparente que permita preguntar qué mecanismos
podrían modificar la polinización y cuáles deberían investigarse primero.

**Transición:** Para entender por qué necesitamos un modelo de este tipo,
primero debemos ver por qué una visita de una abeja no garantiza, por sí sola,
una polinización exitosa.

## Diapositiva 2. La polinización emerge de decisiones locales

**Tiempo aproximado:** 1 minuto

En esta figura se resume el recorrido del polen. Primero, una abeja visita una
flor masculina y retira una fracción del polen disponible. Ese polen pasa a su
cuerpo. Después, si visita una flor femenina receptiva, deposita solamente una
fracción de la carga. Además, parte del polen puede perderse por acicalamiento.

Por lo tanto, contar visitas no es suficiente. Dos cultivos con el mismo número
de flores y abejas pueden producir resultados distintos si cambia la ubicación
de las flores, el orden de las visitas o la probabilidad de movimiento.

Esta es precisamente la razón para usar un modelo basado en agentes: permite
representar cada flor y cada abeja, y después observar cómo muchas decisiones
locales producen un resultado global.

**Transición:** Esta dificultad biológica se puede convertir en una pregunta
computacional concreta, que es la que guía todo el experimento.

## Diapositiva 3. Pregunta de investigación

**Tiempo aproximado:** 55 segundos

La pregunta central fue la siguiente: ¿qué parámetros del cultivo y del
comportamiento de las abejas influyen más sobre el porcentaje de flores
femeninas adecuadamente polinizadas?

Organicé esta pregunta en tres grupos. El primero es la composición del
cultivo: proporción femenina, cantidad de flores y número de abejas. El segundo
es el comportamiento: movimiento, visitas, retirada, depósito y acicalamiento.
El tercero es la geometría espacial: uniforme, tablero, franjas o concentración
de flores masculinas.

La idea es que ninguna de estas dimensiones funciona de manera aislada. La
composición define los recursos, la conducta determina cómo se transportan y
el espacio modifica la posibilidad de encontrarlos.

**Transición:** Para analizar conjuntamente estas dimensiones, construí un
modelo con tres componentes principales: flores, abejas y ambiente.

## Diapositiva 4. Funcionamiento del modelo

**Tiempo aproximado:** 1 minuto y 10 segundos

El ambiente es una cuadrícula de veinte por veinte celdas. Las flores son
agentes estacionarios: tienen sexo, estado fenológico, tiempo de apertura y una
cantidad de polen disponible o recibido.

Las abejas son los agentes móviles. Cada una tiene preferencia floral, carga
corporal de polen, historial de visitas, satisfacción y reglas probabilísticas
de movimiento y acicalamiento.

En cada tick se actualizan primero las flores. Después se aleatoriza el orden
de las abejas, se seleccionan flores candidatas, se realizan las transferencias
y finalmente se registran las métricas.

La salida principal es el porcentaje de flores femeninas que supera un umbral
pedagógico de polen. Es importante señalar desde ahora que el polen y el umbral
se expresan en unidades relativas, no en una medida de campo calibrada.

**Transición:** Antes de pasar al diseño experimental, veamos cómo esas reglas
locales producen un cambio observable durante una ejecución completa.

## Diapositiva 5. Evolución animada de una corrida

**Tiempo aproximado:** 1 minuto

Estas cuatro imágenes no representan simulaciones distintas. Son cuatro
momentos de la misma corrida con diseño de franjas y semilla 2026.

En el tick cero todavía no hay flores femeninas adecuadamente polinizadas. En
el tick 200 aparecen los primeros núcleos verdes y el éxito llega a 17.50 por
ciento. En el tick 400 el proceso atraviesa su fase de mayor crecimiento: 128
de 240 flores femeninas ya superaron el umbral, equivalentes al 53.33 por
ciento. Finalmente, en el tick 800 se alcanzan 149 flores y 62.08 por ciento.

Señala también la curva de la derecha. Su crecimiento y posterior meseta
muestran que la polinización se acumula, pero no de forma indefinida: la
fenología, la disponibilidad de polen y las trayectorias de las abejas limitan
el resultado final.

**Transición:** Una vez observada la dinámica, el siguiente reto fue diseñar un
experimento que separara parámetros, geometría e interacción.

## Diapositiva 6. Diseño experimental

**Tiempo aproximado:** 1 minuto y 20 segundos

El experimento tiene tres partes.

Primero, realicé mil quinientas corridas de sensibilidad. Son quinientas
configuraciones generadas mediante Latin Hypercube Sampling, con tres réplicas
por configuración. El análisis PRCC se calcula sobre la media de esas tres
réplicas.

Segundo, comparé los cuatro diseños espaciales mediante ochenta corridas:
veinte semillas comunes aplicadas a cada diseño. Al reutilizar la misma semilla
como bloque, la comparación es pareada y se controla parte de la variación
estocástica.

Tercero, ejecuté trescientas noventa y seis corridas para cruzar doce niveles de
abundancia de abejas con once proporciones femeninas y tres réplicas por celda.

En total hay mil novecientas setenta y seis simulaciones registradas, sin fallos
observados. Todas conservan identificadores y semillas trazables.

**Transición:** Comenzaré con la geometría, porque es el componente más fácil de
observar directamente antes de pasar a los resultados estadísticos.

## Diapositiva 7. Diseños espaciales

**Tiempo aproximado:** 50 segundos

Aquí se observan los cuatro diseños. Todos mantienen aproximadamente la misma
cantidad total de flores y la misma proporción femenina. Lo único que cambia es
la distribución espacial.

El diseño uniforme mezcla las flores globalmente. El tablero genera una
alternancia espacial. El diseño de franjas intercala zonas masculinas y
femeninas. Finalmente, el diseño concentrado reúne a los donantes masculinos en
una región.

Esta comparación es importante porque, si mantenemos constante la composición,
una diferencia en el resultado puede asociarse a la geometría implementada y
no simplemente a tener más flores masculinas o femeninas.

**Transición:** Al ejecutar veinte bloques por diseño apareció un patrón muy
claro, pero también una diferencia importante entre comparar medias y declarar
un ganador estadístico.

## Diapositiva 8. Comparación de diseños

**Tiempo aproximado:** 1 minuto y 15 segundos

El resultado más evidente es la penalización del diseño concentrado. Su media
fue de 8.29 por ciento, mientras los otros tres diseños se situaron alrededor
de 60 a 64 por ciento.

En las comparaciones pareadas, concentrado quedó entre 51.9 y 55.2 puntos
porcentuales por debajo de los demás diseños. Esa diferencia fue consistente y
los intervalos se mantuvieron alejados de cero.

Sin embargo, no sería correcto decir simplemente que franjas fue el mejor
diseño. Uniforme y franjas no se separaron de forma concluyente, y franjas y
tablero tampoco. La conclusión defendible es que concentrar los donantes fue
claramente desfavorable bajo estas reglas, no que exista un único diseño
universalmente superior.

**Transición:** La geometría explica una parte del comportamiento, pero todavía
queda la pregunta principal: ¿qué parámetros dominan cuando todos varían al
mismo tiempo?

## Diapositiva 9. Sensibilidad PRCC

**Tiempo aproximado:** 1 minuto y 30 segundos

Para responder esa pregunta utilicé el coeficiente de correlación parcial por
rangos, o PRCC. Este coeficiente mide una asociación monotónica entre un
parámetro y la salida después de controlar estadísticamente los demás
parámetros.

El parámetro dominante fue la proporción femenina, con un PRCC de menos 0.799.
Dentro del modelo, al aumentar mucho la proporción femenina disminuyen los
donantes masculinos disponibles.

El segundo parámetro fue el acicalamiento, con menos 0.727, porque retira polen
transferible del cuerpo de la abeja. En sentido positivo destacaron la fracción
de depósito, con 0.657, y la movilidad basal, con 0.586.

Estos coeficientes no demuestran causalidad biológica ni equivalen a una
recomendación de manejo. Describen asociaciones condicionales dentro del rango
de parámetros explorado.

**Transición:** Como el modelo es estocástico, no basta con observar un ranking;
también debemos comprobar si ese ranking cambia al reducir el tamaño de muestra
o al aumentar las réplicas.

## Diapositiva 10. Estabilidad y réplicas

**Tiempo aproximado:** 1 minuto y 5 segundos

La gráfica de la izquierda muestra el diagnóstico de estabilidad. Se tomaron
cincuenta submuestras sin reemplazo para tamaños de 64, 128 y 256, y se comparó
con el resultado completo de 500 configuraciones.

Los cuatro parámetros principales conservaron su signo y su orden mediano. La
dispersión también se hizo más estrecha al aumentar el tamaño. Esto respalda la
estabilidad interna del ranking, aunque no equivale a ejecutar nuevos diseños
LHS independientes.

La gráfica de la derecha muestra que la mediana del error estándar pasó de 1.56
puntos con dos réplicas a 1.54 con tres. La tercera réplica reduce la parte alta
de la variación, pero la mejora mediana es pequeña. Es decir, tres réplicas son
mejores que una, aunque todavía representan un compromiso computacional.

**Transición:** Hasta aquí analizamos parámetros de forma global. Ahora veremos
una interacción concreta y biológicamente intuitiva: cuántas abejas hay y qué
proporción de flores son femeninas.

## Diapositiva 11. Interacción entre abejas y proporción femenina

**Tiempo aproximado:** 1 minuto y 10 segundos

En el mapa de calor, el eje vertical representa el número de abejas y el eje
horizontal la proporción femenina. Los colores claros indican mayor porcentaje
de flores adecuadamente polinizadas.

La media aumentó de 30.82 por ciento con cinco abejas a 64.22 por ciento con
treinta. Sin embargo, entre treinta y cinco y sesenta abejas el beneficio
adicional fue pequeño. Esto indica una zona de rendimientos decrecientes dentro
del modelo.

También se observa que proporciones femeninas altas reducen el éxito incluso
cuando hay muchas abejas. El aumento de polinizadores no compensa completamente
la escasez de flores donantes.

No interpreto este resultado como una densidad recomendada de abejas para un
cultivo real. Es una respuesta del sistema pedagógico que debe calibrarse.

**Transición:** Esta última advertencia conduce a la distinción más importante
de toda la exposición: verificar un programa no es lo mismo que validar su
biología.

## Diapositiva 12. Validez y limitaciones

**Tiempo aproximado:** 1 minuto y 20 segundos

En la columna izquierda se encuentra lo que sí puedo demostrar. El proyecto
supera treinta y cinco pruebas automatizadas, conserva el balance de polen
dentro de tolerancia numérica, registra semillas y réplicas, y presenta
resultados estadísticos internamente estables.

En la columna derecha está lo que todavía falta. Las celdas, los ticks y el
polen deben convertirse a unidades físicas. También se necesitan observaciones
de campo independientes, una relación empírica entre el umbral y el cuajado del
fruto, e información sobre clima, especies y geometría real.

El proyecto ya incorpora la estructura para recibir esos datos y calcular
errores predictivos, pero la plantilla se mantiene vacía deliberadamente. No se
inventaron observaciones para simular una validación.

Por eso la afirmación correcta es que el modelo tiene coherencia computacional
y un diseño estadístico reproducible, pero todavía no posee validación
biológica externa.

**Transición:** Con ese límite claramente establecido, ya podemos volver a la
pregunta inicial y responderla sin exagerar el alcance de los resultados.

## Diapositiva 13. Conclusiones

**Tiempo aproximado:** 1 minuto y 10 segundos

La pregunta inicial era qué componentes influyen más sobre la polinización
simulada. La respuesta se puede resumir en tres puntos.

Primero, importa la composición. Una proporción femenina alta reduce el éxito
cuando los donantes masculinos se vuelven escasos.

Segundo, importa la conducta. El acicalamiento reduce el polen transferible,
mientras el depósito y el movimiento favorecen su llegada a las flores
femeninas.

Tercero, importa el espacio. Concentrar los machos produjo una penalización
marcada, pero los resultados no permiten declarar un ganador universal entre
uniforme y franjas.

El siguiente paso científico es calibrar el modelo con datos de campo y evaluar
sus predicciones en observaciones que no se hayan usado durante la calibración.

**Transición:** Con esto puedo cerrar con una sola idea que resume tanto la
utilidad como el límite del proyecto.

## Diapositiva 14. Cierre y preguntas

**Tiempo aproximado:** 35 segundos

En conclusión, este modelo no pretende reemplazar un experimento agronómico.
Su aporte es identificar qué mecanismos conviene estudiar primero y mostrar
cómo composición, conducta y geometría pueden interactuar en un sistema
espacial y estocástico.

Los resultados son reproducibles y estadísticamente más sólidos, pero las
recomendaciones de campo deben esperar una validación empírica independiente.

Muchas gracias por su atención. Quedo atento a sus preguntas y comentarios.

## Diapositiva 15. Referencias

Esta diapositiva es de respaldo. No es necesario exponerla, salvo que te
pregunten por la base metodológica del protocolo ODD, el muestreo LHS o el
análisis PRCC. Puedes responder: "Las referencias principales están incluidas
en esta diapositiva y desarrolladas con mayor detalle en el informe escrito".

## Recomendaciones de exposición

- No leas las cifras directamente de la pantalla. Mira al público, menciona una
  cifra y señala después su posición en la gráfica.
- En las diapositivas 8 y 9, haz una pausa antes de interpretar. Primero permite
  que el público observe el patrón.
- Repite la frase "dentro del modelo" cuando presentes resultados biológicos.
  Esa expresión protege la interpretación sin restarle valor al trabajo.
- Si te preguntan cuál diseño es el mejor, responde que el concentrado fue
  claramente peor, pero uniforme y franjas no se separaron de forma concluyente.
- Si te preguntan si el modelo está validado, responde que está verificado
  computacionalmente y preparado para validación externa, pero aún no calibrado
  con observaciones de campo.
- Ensaya una vez con cronómetro. Si debes reducir el tiempo, acorta las
  diapositivas 4, 7 y 10; no elimines la explicación de validez de la diapositiva
  12.
