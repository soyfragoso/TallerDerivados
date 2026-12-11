# Delta Hedging Challenge — Guía maestra

**Objetivo:** desarrollar y evaluar una estrategia de cobertura Delta para la cartera SPX de la práctica. Prioridad: maximizar la efectividad oficial de cobertura; objetivo secundario: mejorar P&L neto sin confundir rentabilidad direccional con calidad de hedge.

- Tiempo: 18 horas objetivo; 20 horas máximo.
- Presentación: 5 minutos.
- Repositorio de referencia: `soyfragoso/TallerDerivados`, ruta `practicaDerivados/practica/`.
- Desarrollo: rama `research/delta-hedging-workbook`.
- El repositorio original y sus notebooks/datos no se modifican.

## 1. Principios de trabajo

1. Reproducir el motor y el baseline oficial antes de optimizar.
2. No modificar el motor ni las celdas protegidas del notebook original.
3. No usar información futura (look-ahead); la estrategia solo puede usar `estado`.
4. Las opciones tienen cotización diaria; SPX tiene barras horarias. No inventar precios intradía de opciones.
5. Mantener intacta la métrica oficial y sus convenciones de costes.
6. Evaluar por orden cronológico, distintos regímenes y sensibilidad de parámetros.
7. Reportar por separado métrica M, error, P&L neto, drawdown, costes y turnover.
8. No copiar ni redistribuir datos/notebooks hasta confirmar derechos. El cuaderno de investigación leerá los CSV desde su ubicación original.
9. Evitar ML y modelos sofisticados salvo evidencia clara de valor.
10. No afirmar mejoras sin resultados reproducibles.

## 2. Requisitos de la práctica

### Parte 1 (2 puntos)
- MTM inicial por posición frente al precio de entrada.
- Greeks iniciales Delta, Gamma, Theta y Vega, escalados por contratos y multiplicador.
- Volatilidad implícita estimada a partir de precios de mercado.
- Estrés: SPX −5%, IV +5 puntos porcentuales y un día transcurrido.
- Comparar revaloración Black–Scholes exacta con aproximación por Greeks.

### Parte 2 (8 puntos)
- Implementar `mi_delta_hedge(estado)`; devuelve posición objetivo en SPX.
- El motor llama a la estrategia en cada barra horaria.
- Comparar con `sin_cubrir` y `baseline_bs`.
- Baseline: Delta Black–Scholes, volatilidad fija 18%, rebalanceo al cierre.
- Coste: 2,5 puntos básicos sobre nominal negociado.
- Solo SPX a mercado; sin órdenes limitadas ni stop.
- El motor calcula P&L de opciones, subyacente, interés de caja, dividendos y costes.

Métrica oficial:

\[
M = 10\max\left(0, 1 - \frac{Error_{alumno}}{Error_{baseline}}\right)
\]

No redefinir el error ni el tratamiento de costes del motor. El dataset oculto exige robustez y evita que optimicemos solo para el histórico visible.

El motor oficial define además:

\[
Error_{anual}=Std_{diario}\sqrt{252}+Costes_{totales}\frac{252}{N}
\]

donde N es el número de observaciones diarias de P&L incluidas en el cálculo (el motor excluye la primera diferencia). El baseline del evaluador mantiene la posición actual durante barras intradía y, al cierre, devuelve el negativo del Delta de cartera calculado con IV fija del 18%. La métrica M se calcula con el error anual del alumno dividido por el error anual del baseline.

## 3. Datos y auditoría preliminar

Archivos originales: `datos/cartera.csv`, `datos/opciones_diario.csv`, `datos/spx_horario.csv`, `datos/tbill_3m.csv`.

| Archivo | Filas | Observación preliminar |
|---|---:|---|
| cartera.csv | 20 | 6 columnas; 10 posiciones largas y 10 cortas; 8 vencimientos |
| spx_horario.csv | 3.448 | 496 fechas; 488 con 7 barras y 8 con 4 barras |
| opciones_diario.csv | 3.560 | 20 contratos; sin claves duplicadas observadas |
| tbill_3m.csv | 502 | sin fechas duplicadas observadas |

Hallazgos que requieren seguimiento:
- 13 filas de opciones tienen bid=0, ask>0 y mid>0. No tratarlas automáticamente como missing.
- Ocho fechas SPX con cuatro barras coinciden con festivos de cierre completo: 2024-02-19, 2024-09-02, 2024-11-28, 2025-01-20, 2025-05-26, 2025-06-19, 2025-07-04 y 2025-11-27. Investigar; no borrar ni corregir sin evidencia.
- Hay 8 fechas SPX sin T-bill exacto; el motor usa el último dato disponible mediante asof. Verificar ausencia de look-ahead.

### Parte 1 — cálculo preliminar día 0

Fecha: 2024-01-02. SPX: 4.744,18. T-bill: 5,213%. Dividendo continuo de referencia: 1,2%.

| Posición | Tipo | Strike | Contratos | Entrada | Mid | MTM |
|---|---|---:|---:|---:|---:|---:|
| Mar-2024 | Put | 4.550 | -25 | 46,00 | 40,00 | +15.000 $ |
| Mar-2024 | Call | 4.900 | 10 | 40,42 | 47,55 | +7.130 $ |
| Dic-2024 | Put | 4.500 | -10 | 182,45 | 158,65 | +23.800 $ |
| Dic-2024 | Call | 5.000 | 5 | 198,77 | 233,85 | +17.540 $ |
| **Total** | | | | | | **+63.470 $** |

Greeks agregadas preliminares:
- Delta +1.373,20
- Gamma −0,8939
- Theta +486,26 $ por día calendario
- Vega −14.142,94 $ por punto porcentual de IV

IV estimada por posición: 15%, 11%, 18%, 14%, respectivamente.

Estrés de un día (SPX −5%, IV +5 pp):
- Revaloración exacta BS: −493.909,54 $
- Aproximación Greeks: −421.110,92 $
- Residuo: −72.798,62 $

El shock es grande; la aproximación local por Greeks no recoge todos los efectos no lineales.

## 4. Escalera de estrategias

- **B0:** reproducir baseline oficial exactamente.
- **S1:** Delta con IV de mercado observable, no IV fija 18%.
- **S2:** bandas de no rebalanceo para reducir turnover y costes.
- **S3:** bandas adaptativas según volatilidad realizada/régimen, sin look-ahead.
- **S4 opcional:** corrección Gamma o Delta de mínima varianza, solo si S1–S3 justifican el esfuerzo.

Validar cada candidato con el mismo motor, periodo, cartera, costes y convenciones.

## 5. Metodología

- Separación cronológica calibración/validación; nunca partición aleatoria.
- Evaluar periodos y regímenes de volatilidad distintos.
- Sensibilidad de bandas y parámetros.
- Medir M, error anualizado, P&L neto, drawdown, costes, turnover y riesgo residual.
- Verificar que la estrategia no lee archivos, red ni variables externas.
- Dataset oculto: prueba final fuera de muestra.
- Overlay direccional, si se estudia, debe quedar separado del hedge.

## 6. Calendario de 18 horas

| Fase | Horas | Actividades y entregables |
|---|---:|---|
| 0. Auditoría/preparación | 3 | inspección de motor/datos, entorno, baseline reproducido |
| 1. Análisis exploratorio | 4 | calidad/alineación, cartera/MTM, SPX/volatilidad, IV, Greeks |
| 2. Estrategias/backtest | 5 | S1, S2, S3, comparación, sensibilidad y una mejora justificada |
| 3. Robustez/selección | 3 | validación temporal, regímenes, costes, selección final |
| 4. Informe/entrega | 3 | Parte 1, wrapper final, informe, gráficos, presentación y ZIP |
| **Total** | **18** | **2 horas de contingencia hasta el máximo de 20** |

### Primeras dos horas
1. Confirmar entorno y dependencias.
2. Inspeccionar interfaz, motor y evaluador.
3. Ejecutar intacto el notebook oficial.
4. Registrar baseline y discrepancias.
5. Automatizar auditoría de datos y priorizar incidencias.

## 7. Estructura objetivo del cuaderno

```text
practicaDerivados/practica/
├── datos/                         # originales; no duplicar
├── practica_delta_hedging.ipynb   # referencia; no modificar
└── cuaderno_entrega/
    ├── 00_guia_y_control.ipynb
    ├── 01_data_intelligence.ipynb
    ├── 02_risk_diagnostics.ipynb
    ├── 03_strategy_research.ipynb
    ├── 04_final_results.ipynb
    ├── src/
    ├── reports/
    └── tests/
```

Los notebooks de entrega leerán datos desde `../datos/`. No se copiarán archivos fuente mientras los derechos de redistribución estén pendientes.

## 8. Versionado simplificado

Se utilizarán solo dos hitos de versión:

- **v0.1 — Research & Baseline:** entorno reproducible, auditoría de datos, Parte 1, baseline oficial ejecutado y estrategia candidata investigada.
- **v1.0 — Final Delivery:** estrategia elegida y validada, cuaderno completo, pruebas, informe ejecutivo, presentación y paquete final reproducible.

Los avances intermedios se agruparán en commits descriptivos dentro de la rama de investigación. No se crearán versiones numeradas para cada notebook o pequeño cambio. Cada hito debe registrar pruebas, comandos, métricas, decisiones y limitaciones. Excluir credenciales, entornos virtuales, cachés y temporales.

## 9. Presentación de 5 minutos

1. Problema y cartera SPX (45 s).
2. Diagnóstico y limitaciones del baseline (60 s).
3. Estrategia seleccionada (75 s).
4. Resultados: M, error, costes, P&L y drawdown (75 s).
5. Conclusiones, robustez y límites (45 s).

Solo comunicar resultados medidos y reproducibles.

## 10. Fuera de alcance salvo justificación

Trading real, ML sin evidencia, modelos sofisticados ornamentales, datos externos para favorecer el backtest y bonus WTI/clase_1 salvo tiempo sobrante.

## 11. Bitácora y estado actual

### Sesión inicial — auditoría documental
- Notebook oficial: 13 celdas; motor/evaluador marcados NO MODIFICAR.
- Estrategia invocada en cada barra; opciones diarias actualizadas al cierre y mantenidas durante intradía.
- Baseline rebalancea al cierre y usa IV 18%.
- Coste del motor: `abs(trade) * spot * 2.5 / 10000`.
- Valuación de opciones usa mid si está disponible; si falta, BS con última IV conocida o 15% inicial.
- `estado` incluye spot, historial spot hasta la barra, cartera activa, precios de opciones, r, q y posición actual.
- MTM/Greeks/estrés anteriores son cálculos independientes de Parte 1; **el backtest baseline todavía no se ha ejecutado y no debe darse por reproducido**.

### Próximas acciones
1. Instalar requirements en entorno reproducible.
2. Ejecutar notebook oficial sin modificar.
3. Registrar Error anual, Std diario, P&L final, drawdown y costes.
4. Investigar festivos anómalos y medir impacto.
5. Verificar calendario, cobertura de cotizaciones y asof.
6. Iniciar B0/S1 solo tras validar baseline.

### Registro por sesión
Añadir fecha, duración, archivos/celdas revisados, comandos, resultados, incidencias, decisiones y siguiente paso.
