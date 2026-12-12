# Registro de decisiones — Delta Hedging Challenge

**Proyecto:** TallerDerivados
**Rama de investigación:** `research/delta-hedging-workbook`
**Hitos:** v0.1 — Research & Baseline | v1.0 — Final Delivery
**Última actualización:** 2026-12-11

## Propósito

Este documento registra las decisiones metodológicas y técnicas que afectan al desarrollo de las estrategias de cobertura. Su objetivo es mantener la trazabilidad, justificar los cambios y distinguir hipótesis, resultados observados y conclusiones.

Una estrategia no se considerará aceptada para la entrega final solo por presentar un buen P&L: deberá demostrar una mejora reproducible en la efectividad de cobertura y un comportamiento razonable en costes, drawdown y pruebas de robustez.

## D-001 — Conservar el motor y la evaluación oficiales

**Estado:** Aceptada

**Decisión:** Mantener sin modificaciones las celdas protegidas del cuaderno oficial, especialmente el motor de backtesting y la evaluación de resultados.

**Motivación:** Garantizar que todas las estrategias se comparen bajo las mismas condiciones y con la métrica oficial.

**Implementación:** Las estrategias se desarrollan en copias experimentales. Solo se modifica la celda destinada al alumno; las celdas protegidas se verifican contra el original.

**Consecuencia:** Se preserva la comparabilidad y la integridad del ejercicio.

## D-002 — Utilizar el baseline oficial como referencia

**Estado:** Aceptada

**Decisión:** Utilizar `Baseline BS (diario, σ=18%)` como referencia para evaluar la efectividad de cobertura.

**Motivación:** Se necesita una referencia común para medir las mejoras de las estrategias.

**Métrica oficial:**

`M = 10 × max(0, 1 − Error_estrategia / Error_baseline)`

Un valor mayor de M indica una reducción mayor del error anual frente al baseline. El baseline tiene M = 0 por definición. El P&L, el drawdown y los costes se analizan como métricas complementarias, no como sustitutos de M.

**Baseline observado:**

| Métrica | Sin cubrir | Baseline BS |
|---|---:|---:|
| Error anual ($) | 1.680.387 | 404.363 |
| Std diario ($) | 105.854 | 24.265 |
| P&L final ($) | 2.868.248 | -263.297 |
| Max Drawdown ($) | -2.067.931 | -605.555 |
| Costes ($) | 0 | 37.638 |
| M | 0,0000 | 0,0000 |

## D-003 — Implementar S1: Market-IV Delta

**Estado:** Experimental validada; pendiente de pruebas de robustez.

**Decisión:** Sustituir la volatilidad fija del 18 % por una volatilidad implícita inferida a partir del precio de opción disponible para el motor en cada cierre.

**Motivación:** Una volatilidad dinámica puede representar mejor las condiciones de mercado que un supuesto constante.

**Reglas metodológicas:**
- Rebalancear exclusivamente al cierre diario, igual que el baseline.
- Calcular la IV por contrato a partir del precio disponible y resolverla con el método de inversión de Black–Scholes.
- Conservar la última IV válida de cada contrato cuando no pueda obtenerse una nueva.
- Utilizar un fallback del 18 % cuando todavía no exista una IV válida en la memoria de la estrategia.
- No operar intradía con cotizaciones de opciones que pueden estar desactualizadas.
- No utilizar información futura ni alterar el motor oficial.

**Resultados observados:**

| Métrica | Baseline BS | S1 Market-IV |
|---|---:|---:|
| Error anual ($) | 404.363 | 381.638 |
| Std diario ($) | 24.265 | 22.798 |
| P&L final ($) | -263.297 | -106.457 |
| Max Drawdown ($) | -605.555 | -482.827 |
| Costes ($) | 37.638 | 38.756 |
| M | 0,0000 | 0,5620 |

**Conclusión provisional:** S1 reduce el error anual aproximadamente un 5,62 % respecto al baseline. También mejora el P&L final y reduce el drawdown, con un incremento moderado de costes.

**Limitación importante:** El motor entrega a la estrategia el precio de opción disponible al cierre. Ese precio puede ser un mid de mercado o una valoración calculada por el propio motor cuando falta una cotización. Por ello, no todas las IV inferidas representan observaciones nuevas de mercado. La denominación Market-IV describe el método de inferencia, no garantiza que cada dato sea una cotización observada.

**Evidencia:** `reports/experiments/S1_market_iv_delta_run.ipynb`.

## D-004 — Investigar S2: bandas de rebalanceo

**Estado:** Experimental validada; pendiente de pruebas de robustez.

**Decisión:** Mantener el cálculo de delta de S1, pero operar únicamente cuando la diferencia entre la posición objetivo y la posición actual supere el umbral definido en cada variante.

**Variantes evaluadas:**
- S2-02: banda relativa del 2 %.
- S2-05: banda relativa del 5 %.
- S2-10: banda relativa del 10 %.
- Umbral absoluto mínimo provisional: 5 unidades SPX.

**Hipótesis:** Reducir el turnover y los costes de transacción sin perder demasiada efectividad de cobertura.

**Resultados observados:**

| Métrica | Baseline BS | S1 Market-IV | S2 2 % | S2 5 % | S2 10 % |
|---|---:|---:|---:|---:|---:|
| Error anual ($) | 404.363 | 381.638 | 379.719 | 382.325 | 374.322 |
| Std diario ($) | 24.265 | 22.798 | 22.805 | 23.138 | 22.833 |
| P&L final ($) | -263.297 | -106.457 | -110.713 | -77.984 | -67.272 |
| Max Drawdown ($) | -605.555 | -482.827 | -479.957 | -419.659 | -418.781 |
| Costes ($) | 37.638 | 38.756 | 34.771 | 29.505 | 23.299 |
| M | 0,0000 | 0,5620 | 0,6095 | 0,5450 | 0,7429 |

**Conclusión provisional:** S2-10 presenta el menor error anual, el mayor M y los menores costes entre las variantes evaluadas. S2-05 presenta menor drawdown y mejor P&L que S2-10, por lo que la elección depende del objetivo prioritario. Estos resultados son exploratorios y no constituyen una validación independiente: las variantes se evaluaron sobre el periodo completo utilizado hasta ahora.

**Evidencia:** reports/experiments/S2_band_02_run.ipynb, S2_band_05_run.ipynb, S2_band_10_run.ipynb y reports/experiment_results.csv.

## D-005 — Validación temporal y prevención de data leakage

**Estado:** Diseño metodológico acordado; pendiente de implementación y validación.

**Decisión:** No utilizar una partición aleatoria simple de filas. Se realizará una separación retrospectiva cronológica y se volverán a ejecutar desde cero el baseline y todas las estrategias congeladas, evaluando el tramo final por separado.

**Motivación:** Las observaciones financieras tienen dependencia temporal. Mezclar aleatoriamente fechas puede introducir información futura en el diseño o evaluación y producir estimaciones demasiado optimistas.

**Partición inicial propuesta:**
- 75 % inicial de las sesiones para desarrollo: aproximadamente 372 de las 496 fechas SPX disponibles.
- 25 % final para validación temporal: aproximadamente 124 sesiones.
- El corte se realizará por fechas únicas de sesión, nunca por filas individuales. Todas las barras intradía de una sesión y las observaciones asociadas se mantendrán en el mismo bloque.
- El porcentaje se confirmará tras inspeccionar las fechas exactas, la continuidad de la cartera y la cobertura de opciones y tipos.

**Protocolo de ejecución:**
1. Congelar antes de consultar nuevos resultados las reglas y parámetros del baseline, S1 y S2-02/S2-05/S2-10. No seleccionar únicamente S2-10.
2. Conservar los CSV originales sin alterarlos y no modificar las celdas protegidas del motor oficial.
3. Ejecutar el backtest cronológicamente desde el primer día. El estado legítimo de la estrategia (por ejemplo, última IV válida conocida) podrá pasar del desarrollo a validación porque representa información histórica disponible en ese momento; no se permitirá inicializarlo con datos futuros.
4. Calcular y presentar las métricas de desarrollo y validación por separado, con las mismas fechas para todas las estrategias, costes y reglas de ejecución.
5. Documentar el número de sesiones, fecha de corte, rango temporal, datos ausentes y cualquier discontinuidad.
6. No ajustar bandas ni reglas tras observar la validación. Cualquier ajuste posterior convierte ese bloque en desarrollo y exige una nueva prueba independiente.

**Limitación de independencia:** S1 y S2 ya se evaluaron previamente sobre el periodo completo y S2-10 destacó en los resultados agregados. Por ello, aunque volvamos a ejecutar todo desde cero y ocultemos las métricas de validación durante el desarrollo, no podemos borrar el conocimiento previo ni afirmar que el 25 % final sea un holdout completamente virgen. Lo etiquetaremos como validación retrospectiva temporal con riesgo de sesgo por selección previa. Para una afirmación confirmatoria se necesitarán datos nuevos o independientes.

**Criterios de evaluación:** Error anual y M como métricas principales; desviación diaria, costes, turnover, P&L y drawdown como métricas complementarias. Se evaluará la estabilidad de la ventaja entre bloques, no solo el agregado.

**Extensión posterior:** Si el tamaño muestral lo permite, aplicar walk-forward y block bootstrap sobre los errores diarios para estudiar estabilidad e incertidumbre, sin sustituir la evaluación cronológica.

**Conclusión esperada:** Considerar una estrategia candidata solo si mejora el error de cobertura de forma consistente y sus costes y drawdown son aceptables. La validación retrospectiva será evidencia adicional, no prueba definitiva independiente.


## Política de investigación

1. No modificar las celdas protegidas del ejercicio.
2. Registrar las decisiones y sus hipótesis antes de seleccionar una estrategia final.
3. Separar hipótesis, resultados observados y conclusiones.
4. No seleccionar estrategias exclusivamente por su P&L.
5. Conservar los notebooks ejecutados y sus métricas.
6. Comprobar estabilidad y sensibilidad antes de aceptar una estrategia.
7. Reservar la evaluación final fuera de muestra para la validación definitiva.
8. No copiar, redistribuir ni publicar los CSV originales sin confirmar los permisos correspondientes.

## Estados del registro

- **Propuesta:** hipótesis pendiente de implementar.
- **En experimentación:** variante implementada o pendiente de completar su evaluación.
- **Experimental validada:** ejecución correcta y resultados medidos; aún puede requerir robustez.
- **Aceptada:** decisión incorporada a la metodología final.
- **Descartada:** variante evaluada que no cumple los criterios de selección.

## Plantilla para nuevas decisiones

### D-XXX — Título de la decisión

**Estado:** Propuesta / En experimentación / Experimental validada / Aceptada / Descartada.

**Decisión:** Qué se cambia o qué se propone.

**Motivación:** Qué problema o hipótesis aborda.

**Alternativas consideradas:** Otras opciones evaluadas.

**Diseño experimental:** Parámetros, frecuencia, datos disponibles y restricciones.

**Resultados:** Métricas comparables frente al baseline y estrategias anteriores.

**Conclusión:** Qué evidencia respalda la decisión.

**Limitaciones y riesgos:** Qué no podemos concluir todavía.

**Evidencia:** Rutas a notebooks, tablas y gráficos.

## D-006 — Data Intelligence: auditoría inicial

**Estado:** PASS estructural / WARNING analítico
**Fecha de registro:** 2026-12-11

Se completó una auditoría de solo lectura de los cuatro archivos originales.

Hallazgos:
- Los cuatro CSV no presentan valores ausentes ni duplicados completos.
- SPX contiene 3.448 barras y 496 fechas; ocho fechas tienen cuatro barras y coinciden con festivos bursátiles estadounidenses identificados.
- Los retornos intradía y entre sesiones muestran extremos distintos. El máximo intradía es +6,8254% el 2025-04-09 a las 14:00.
- Opciones presenta 13 cotizaciones con bid cero y 206 observaciones con spread relativo superior al 10%. Destaca una call strike 5000 del 2024-02-12 con spread relativo aproximado de 194,14%.
- La serie T-Bill permite consulta as-of para todas las fechas SPX; la antigüedad máxima observada es de tres días.
- Hay cuatro posiciones activas al inicio de validación.
- Cuatro posiciones vencen el 2025-12-19, un día después del último dato de mercado.

**Decisiones:**
1. No eliminar ni modificar observaciones en esta fase.
2. Investigar los extremos de SPX y el calendario de las ocho fechas especiales.
3. Evaluar el efecto de cotizaciones de opciones con bid cero y spreads amplios.
4. Mantener el tratamiento T-Bill as-of sin look-ahead.
5. Mantener las cuatro posiciones activas al inicio de validación.
6. Tratar las cuatro posiciones con vencimiento posterior al último dato como exposición terminal censurada.

El detalle cuantitativo y las tablas se encuentran en `research_v2/01_DATA_AUDIT.md`.

Esta decisión no selecciona ninguna estrategia ni utiliza resultados de experimentos exploratorios anteriores.


## D-007 — Revisión de extremos SPX y cotización de opciones

**Estado: WARNING — revisión de procedencia pendiente.**

1. SPX, 2025-04-09: retorno intradía de +6.8254% entre las barras de las 13:00 y 14:00 (5,033.84 a 5,377.42). La secuencia temporal es continua y no demuestra por sí sola un error. Se conserva el dato sin corrección ni exclusión. Pendiente verificar fuente, zona horaria y construcción de las barras.
2. Opción call, strike 5000, vencimiento 2024-12-20, fecha 2024-02-12: bid 11.10, ask 746.50 y mid 378.80. El mid es coherente con el punto medio y con observaciones cercanas, pero el spread es extraordinario. Se conserva la observación original y se clasifica como cotización sospechosa; no se sustituye ningún precio.
3. No se modifican los CSV originales ni la metodología del motor oficial.
4. Antes de construir el motor de investigación se investigará la procedencia de ambas series y la naturaleza de las ocho fechas festivas con barras SPX.

## D-008 — Descripción oficial y procedencia de los datos

**Estado: WARNING — procedencia externa no identificada y calendario inconsistente.**

La documentación del notebook oficial (celda Markdown 1) declara:

- `spx_horario.csv`: barras horarias del S&P 500 durante la sesión regular NYSE, 10:00–16:00 ET.
- `opciones_diario.csv`: precios reales de cierre diario (`bid`, `ask`, `mid`) de las opciones de la cartera.
- `tbill_3m.csv`: tipo libre de riesgo diario T-Bill a tres meses, expresado como porcentaje anual.
- `cartera.csv`: 20 posiciones en opciones SPX con vencimientos trimestrales y anuales.

La documentación no identifica proveedor, fuente original, procedimiento de descarga ni licencia de uso.

**Discrepancia:** las ocho fechas identificadas previamente como festivos bursátiles estadounidenses contienen cuatro barras SPX entre las 10:00 y las 13:00 ET. Esto contradice la descripción de barras de sesión regular NYSE. No se puede determinar todavía si se trata de datos sintéticos, una fuente distinta, un calendario incorrecto o un problema de construcción del archivo.

**Decisiones:**
1. Mantener intactos los CSV originales.
2. No eliminar ni corregir las ocho fechas hasta aclarar su procedencia.
3. No atribuir los datos a un proveedor sin evidencia documental.
4. Mantener el salto intradía del 2025-04-09 y la cotización anómala de opciones como observaciones bajo revisión.
5. Investigar la procedencia y el calendario antes de construir el motor de investigación definitivo.

## D-009 — Contraste externo del calendario y del evento del 9 de abril

**Estado: WARNING — inconsistencia de calendario confirmada; procedencia de barras pendiente.**

Se contrastaron las ocho fechas con el calendario de negociación publicado por NYSE Group / ICE para 2024 y 2025.

Resultado: las ocho fechas corresponden a cierres completos del mercado de acciones de NYSE. Las cuatro barras observadas entre las 10:00 y las 13:00 ET en cada una no son compatibles con una sesión regular de NYSE.

Fuentes:
- NYSE Group / ICE, calendario de festivos y cierres anticipados 2024–2026, publicado el 10-11-2023.
- NYSE / ICE, calendario anual de negociación 2025.

Respecto al 2025-04-09, Reuters documenta una subida diaria del S&P 500 del 9,52% asociada a la pausa arancelaria. Una presentación que cita FactSet también muestra un movimiento intradía extraordinario. Esto hace plausible el episodio, pero no valida la barra concreta de 13:00 a 14:00 del CSV.

**Decisiones:**
1. Mantener las ocho fechas en los datos originales y clasificarlas como discrepancia confirmada frente a la descripción de sesión regular.
2. No utilizar esas barras como evidencia de sesiones regulares hasta determinar su procedencia y tratamiento correcto.
3. Mantener el salto del 2025-04-09 sin corregir ni excluir.
4. No afirmar que la fuente del CSV sea NYSE, FactSet, Reuters u otro proveedor.
5. Investigar si las barras festivas proceden de una transformación, simulación o calendario incorrecto.

## D-010 — Congelar el baseline temporal de research_v2

**Estado:** OK — referencia temporal reproducida y congelada.
**Fecha:** 2026-12-12

**Decisión:** Adoptar Baseline BS (diario, sigma=18%) como referencia temporal de research_v2, obtenido mediante una única ejecución continua del motor independiente instrumentado.

**Desarrollo:** 2024-01-02 a 2025-06-24; 372 cierres, 371 cambios diarios y ancla EOD 2024-01-02.

**Validación retrospectiva:** 2025-06-25 a 2025-12-18; 124 cierres, 124 cambios diarios y ancla EOD 2025-06-24.

**Resultados de referencia:**

| Métrica | Desarrollo | Validación |
|---|---:|---:|
| Error anual ($) | 425.563,3720 | 334.301,3221 |
| Std diario ($) | 25.405,6295 | 20.436,3123 |
| P&L final del tramo ($) | -338.358,5676 | 75.061,4767 |
| Max Drawdown ($) | -605.554,9525 | -124.616,1551 |
| Costes ($) | 32.773,8847 | 4.864,0091 |
| Turnover ($) | 131.095.538,9559 | 19.456.036,2670 |

**Conciliación:** los costes de ambos segmentos suman 37.637,8938 $, coincidiendo con el coste total de la ejecución completa.

**Continuidad:** no se reiniciaron cartera de opciones, caja, posición SPX ni historial en la frontera temporal.

**Evidencia:** snapshot del motor oficial, motor instrumentado, módulo `segment_metrics.py` y CSV de referencia en `research_v2`.

**Limitaciones:** la validación es retrospectiva y no constituye un holdout completamente virgen. El usuario conoce resultados exploratorios previos; se reconoce ese posible sesgo. Los resultados exploratorios anteriores se conservan como historial, pero quedan excluidos de la selección de parámetros y de los resultados de research_v2. Las métricas de desarrollo y validación se compararán exclusivamente contra el baseline de su mismo periodo.

## D-011 — Panel experimental basado en resultados temporales

**Estado:** OK — diseño adoptado; ejecución de validación pendiente.
**Fecha:** 2026-12-12

**Decisión:** Utilizar exclusivamente los resultados de `research_v2/results/development/` y `research_v2/results/validation/` como fuente de datos para las comparaciones del panel experimental.

**Implementación prevista:**
- Leer por separado `baseline_metrics.csv` y `strategy_metrics.csv` en cada segmento.
- Comparar cada estrategia con el baseline del mismo segmento.
- Mostrar desarrollo y validación en tablas y gráficos separados.
- Calcular M frente al error anual del baseline correspondiente.
- No importar resultados exploratorios anteriores ni resultados de notebooks históricos.
- No ejecutar estrategias ni seleccionar parámetros desde el panel.

**Esquema de estrategias:** una fila por estrategia con las columnas `Estrategia`, `Error anual ($)`, `Std diario ($)`, `P&L final ($)`, `Max Drawdown ($)`, `Costes ($)` y `Turnover ($)`.

**Limitación:** el panel es una herramienta de seguimiento y comparación; no demuestra robustez ni elimina el sesgo retrospectivo.

## D-012 — Primera estrategia: cobertura diaria con banda de tolerancia

**Estado:** OK — metodología aprobada; implementación pendiente.
**Fecha:** 2026-12-12

**Decisión:** La primera familia experimental utilizará exclusivamente rebalanceos al cierre diario, manteniendo la frecuencia de decisión del Baseline BS.

**Hipótesis:** una banda de no-rebalanceo puede reducir costes y turnover sin deteriorar sustancialmente la eficacia de cobertura.

**Variables:** bandas iniciales de 0, 10, 25, 50 y 100 unidades de posición SPX.

**Elementos congelados:** motor instrumentado, valoración Black-Scholes, volatilidad del 18 %, cartera, datos, costes y fórmula oficial de evaluación.

**Regla general:** en cada cierre se calculará la posición SPX objetivo. Si la diferencia absoluta entre posición objetivo y posición actual supera la banda, se rebalanceará; de lo contrario, se conservará la posición actual. No se tomarán decisiones intradía.

**Selección:** parámetros seleccionados exclusivamente con resultados de desarrollo. La banda elegida quedará congelada antes de evaluar validación.

**Control:** la banda cero deberá reproducir el Baseline BS diario. Cualquier discrepancia deberá investigarse antes de comparar bandas superiores.

**Limitación:** las bandas se expresan en unidades de posición SPX, no en dólares de exposición.

## D-013 — Selección y congelación de banda diaria

**Estado:** OK — parámetro seleccionado para validación retrospectiva.

Se compararon bandas de no-rebalanceo de 0, 10, 25, 50 y 100 contratos SPX durante el periodo de desarrollo (2024-01-02 a 2025-06-24).

Criterio primario: minimizar el error anual definido por el protocolo.
Criterios secundarios: costes, turnover, P&L y drawdown.

Resultados:
- Banda 0: error anual 425,563.37; costes 32,773.88.
- Banda 10: error anual 425,189.45; costes 32,200.74.
- Banda 25: error anual 424,297.35; costes 30,744.42.
- Banda 50: error anual 425,373.84; costes 28,564.62.
- Banda 100: error anual 422,998.62; costes 25,082.66.

Se selecciona banda 100 por presentar el menor error anual entre las configuraciones evaluadas. La mejora frente a banda 0 es 0.6027%.

La desviación diaria aumenta y el máximo drawdown empeora frente al baseline. La reducción del error anual está asociada principalmente al ahorro de costes, por lo que no se interpreta como una mejora general del riesgo.

El parámetro queda congelado en 100 contratos SPX antes de ejecutar la validación retrospectiva. No se modificarán parámetros utilizando los resultados de validación.

Artefacto:
research_v2/results/development/daily_band_comparison.csv


## D-014 — Congelación S1 + banda diaria de 50 contratos

**Estado:** CONGELADA PARA VALIDACIÓN.

**Fecha:** 2026-12-12.

**Decisión:** seleccionar S1 (Delta calculada con IV observada,
fallback del 18%) combinada con una banda diaria de 50 contratos.

**Universo de selección:** exclusivamente desarrollo,
2024-01-02 a 2025-06-24, 371 cambios diarios.

**Resultados de desarrollo:**
- Error anual: 400684.262672.
- Desviación diaria: 24063.904095.
- P&L final: -143499.561404.
- Max Drawdown: -483402.328268.
- Costes: 27503.507617.
- Turnover: 110014030.466332.

**Justificación:** presenta el menor error anual entre las
configuraciones S1 evaluadas. Reduce costes y turnover respecto
a S1 sin banda. La mejora no implica mayor P&L y la desviación
diaria aumenta ligeramente.

**Alternativas:** las bandas 0, 10 y 25 presentan mayor error.
La banda 100 reduce costes adicionales, pero empeora el error
anual y la desviación diaria.

**Restricción:** los parámetros quedan congelados. No se
ajustarán utilizando resultados de validación.

**Siguiente paso:** evaluación temporal de validación
2025-06-25 a 2025-12-18, con ancla 2025-06-24.


## D-015 — Selección y congelación de S3-B adaptativa

**Estado:** CONGELADA PARA VALIDACIÓN TEMPORAL RETROSPECTIVA.

**Fecha:** 2026-12-12.

**Decisión:** seleccionar S3-B como candidato principal de la familia
de bandas adaptativas. Se conserva D-014 (S1 + banda fija 50) como
alternativa de referencia.

**Universo de selección:** exclusivamente desarrollo,
2024-01-02 a 2025-06-24, 371 cambios diarios.

**Señal de volatilidad:**
- Volatilidad realizada: desviación estándar muestral de 20
  rendimientos logarítmicos diarios, anualizada con raíz de 252.
- Señal retrasada una sesión para evitar look-ahead.
- Umbral inferior: 0.11175192.
- Umbral superior: 0.14328935.
- Umbrales calculados exclusivamente con desarrollo.

**Parámetros congelados de S3-B:**
- Régimen bajo: banda 100 contratos SPX.
- Régimen medio: banda 50 contratos SPX.
- Régimen alto: banda 0 contratos SPX.
- Historial insuficiente: banda 0, equivalente al objetivo S1.

**Resultados de desarrollo:**
- Error anual: 399780.760231.
- Desviación diaria: 23987.962573.
- P&L final: -111151.933841.
- Max Drawdown: -483514.929404.
- Costes: 27948.165622.
- Turnover: 111792662.488834.
- M frente al baseline del periodo: 0.605847.

**Comparación y justificación:** S3-B presenta el menor error anual
entre las configuraciones S3 evaluadas y una mejora aproximada del
0.99% frente a S1 sin banda. Frente a D-014, la reducción del error
es pequeña (aproximadamente 0.225%). S3-B también presenta menor
desviación diaria y mayor P&L que D-014, pero costes y turnover
ligeramente superiores y un drawdown marginalmente más negativo.

La selección prioriza el error de cobertura oficial. No implica
superioridad universal en todas las métricas ni demuestra robustez.

**Alternativa:** S3-A (bandas 50/50/0), no seleccionada.

**Restricción:** bandas y umbrales quedan congelados. No se
modificarán utilizando resultados de validación.

**Siguiente paso:** ejecutar una única evaluación temporal continua
de S3-B y calcular exclusivamente el segmento de validación
2025-06-25 a 2025-12-18, con ancla 2025-06-24.

**Limitación metodológica:** la validación es retrospectiva y no
constituye un holdout completamente virgen, dado que existió
conocimiento previo de resultados exploratorios.

**Artefactos:**
- research_v2/results/development/s3_adaptive_band_comparison.csv
- research_v2/results/development/s3_regime_strategy_metrics.csv
- research_v2/results/development/strategy_metrics.csv


## D-016 — Resultado de validación temporal retrospectiva de S3-B

**Estado:** OK — evaluación completada; S3-B supera las referencias
comparadas en error anual durante el periodo de validación.

**Fecha:** 2026-12-12.

**Decisión:** conservar S3-B (Adaptive Band 100/50/0) como candidato
principal de investigación. D-014 permanece como alternativa
comparativa y Baseline BS como referencia oficial.

**Periodo evaluado:**
- Desarrollo: 2024-01-02 a 2025-06-24.
- Validación retrospectiva: 2025-06-25 a 2025-12-18.
- Ancla de validación: 2025-06-24.
- 124 observaciones EOD y 124 cambios diarios en validación.
- Una única trayectoria continua de 496 sesiones; no se reiniciaron
  cartera, caja, posición SPX ni historial en la frontera temporal.

**Parámetros evaluados, congelados mediante D-015:**
- Volatilidad realizada: desviación estándar muestral de 20
  rendimientos logarítmicos, anualizada con raíz de 252 y retrasada
  una sesión.
- Umbral inferior: 0.11175192.
- Umbral superior: 0.14328935.
- Banda baja: 100 contratos SPX.
- Banda media: 50 contratos SPX.
- Banda alta: 0 contratos SPX.

**Resultados de validación S3-B:**
- Error anual: 303668.757281.
- Desviación diaria: 18543.567917.
- P&L final del tramo: 35250.331761.
- Max Drawdown: -119596.061899.
- Costes: 4575.571714.
- Turnover: 18302286.855495.
- Error anual del Baseline BS: 334301.322055.
- Mejora del error frente al baseline: 9.163160%.
- M oficial: 0.916316.

**Comparación:** S3-B presenta menor error anual que:
- Baseline BS: mejora del 9.16%.
- S1 sin banda: mejora aproximada del 3.38%.
- D-014 (S1 + banda 50): mejora aproximada del 3.93%.

Frente a D-014 también presenta menor desviación diaria,
mayor P&L final, drawdown menos profundo y menores costes
y turnover en este periodo.

Estos resultados no demuestran superioridad universal ni
garantizan comportamiento futuro. La selección de parámetros
no se ha revisado ni optimizado con datos de validación.

**Controles superados:**
1. 496 sesiones completas y cronológicas.
2. Continuidad de la trayectoria entre desarrollo y validación.
3. Ancla del 2025-06-24 y 124 cambios diarios verificados.
4. Costes y turnover conciliados.
5. Parámetros congelados respetados.
6. Serie de validación rebasada a cero en el ancla mediante
   las columnas `pnl_validacion_acumulado` y
   `pnl_validacion_diario`.
7. Resultados exploratorios anteriores excluidos de la selección
   de parámetros de research_v2.

**Limitación metodológica:** validación retrospectiva, no holdout
completamente virgen, debido al conocimiento previo de resultados
exploratorios. No se modifican los parámetros a partir de este
resultado.

**Artefactos:**
- research_v2/results/validation/s3b_validation_metrics.csv
- research_v2/results/daily_series/S3B_validation_path.csv
- research_v2/reports/temporal_comparison.csv
- research_v2/reports/regime_comparison.csv

## D-017 — Resultado de validación temporal retrospectiva de S3-B

**Fecha:** 2026-12-12
**Estado:** VALIDACIÓN COMPLETADA — CANDIDATA PRINCIPAL CONSERVADA

### 1. Protocolo

Se ejecutó S3-B sobre el periodo de validación congelado:

- Ancla: 2025-06-24.
- Validación: 2025-06-25 a 2025-12-18.
- Observaciones EOD: 124.
- Cambios diarios: 124.
- Ejecución continua desde el periodo de desarrollo, sin reiniciar posiciones,
  caja, opciones activas ni estado de la estrategia.
- Parámetros congelados en desarrollo:
  - Umbral inferior: 0.11175192.
  - Umbral superior: 0.14328935.
  - Banda baja: 100.
  - Banda media: 50.
  - Banda alta: 0.
- Señal de volatilidad realizada: desviación estándar muestral de 20
  rendimientos logarítmicos diarios, anualizada con sqrt(252) y desplazada
  una sesión para evitar look-ahead.

La validación es retrospectiva, no un holdout completamente virgen,
porque se habían observado resultados exploratorios anteriores.

### 2. Resultados

| Métrica | Baseline BS | S3-B |
|---|---:|---:|
| Error anual ($) | 334301.322055 | 303668.757281 |
| Desviación diaria ($) | 20436.312302 | 18543.567917 |
| P&L final ($) | 75061.476678 | 35250.331761 |
| Max Drawdown ($) | -124616.155086 | -119596.061899 |
| Costes ($) | 4864.009067 | 4575.571714 |
| Turnover ($) | 19456036.266966 | 18302290.00 |
| M | 0.000000 | 0.916316 |

S3-B reduce el error anual un 9.16316% frente al baseline.
También presenta menor desviación diaria, menor drawdown absoluto,
menores costes y menor turnover. Su P&L final es inferior al baseline.

### 3. Comparación con otras estrategias

- S1 sin banda: error anual 314306.447100.
- D-014, S1 con banda 50: error anual 316084.428258.
- S2, Daily Band 100: error anual 325483.531034.
- S3-B: error anual 303668.757281.

S3-B obtiene el menor error anual entre los candidatos comparados
en este periodo de validación.

### 4. Integridad y conciliación

- Una fila de métricas para S3-B.
- 125 filas de trayectoria: ancla más 124 sesiones de validación.
- Costes conciliados con el registro diario.
- Turnover conciliado con el registro diario.
- Ejecución continua confirmada.
- La trayectoria exporta por separado:
  - pnl_acum: acumulado desde el inicio de la ejecución.
  - pnl_validacion_acumulado: acumulado respecto al ancla de validación.
  - pnl_validacion_diario: variación diaria de validación.

Para análisis y presentación del periodo de validación se utilizará
pnl_validacion_acumulado, no pnl_acum.

### 5. Decisión

Se conserva S3-B como candidata principal de investigación y D-014
como alternativa fija. No se reajustan umbrales ni bandas después de
observar la validación.

El resultado respalda la selección por el criterio primario de error
de cobertura, pero no demuestra superioridad universal ni rentabilidad
superior. La interpretación debe considerar conjuntamente error,
costes, turnover, P&L y drawdown.

Esta decisión no modifica el notebook oficial, el motor de evaluación,
los datos originales ni la metodología oficial de cálculo de M.
