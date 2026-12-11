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
