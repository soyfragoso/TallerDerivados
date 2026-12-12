# Data Intelligence — Auditoría inicial

**Investigación:** Delta Hedging Challenge — Research v2  
**Estado:** PASS de ejecución; WARNING en observaciones pendientes  
**Alcance:** auditoría de solo lectura. Los CSV originales no se modificaron.

## 1. Integridad estructural

| Archivo | Filas | Columnas | Ausentes | Duplicados completos |
|---|---:|---:|---:|---:|
| cartera.csv | 20 | 6 | 0 | 0 |
| spx_horario.csv | 3.448 | 4 | 0 | 0 |
| opciones_diario.csv | 3.560 | 7 | 0 | 0 |
| tbill_3m.csv | 502 | 2 | 0 | 0 |

No se detectaron valores ausentes ni duplicados completos en los archivos.

## 2. SPX: estructura temporal

- Periodo: 2024-01-02 a 2025-12-18.
- Fechas únicas: 496.
- Barras: 3.448.
- Timestamps inválidos: 0.
- Timestamps duplicados: 0.
- Precios no positivos: 0.
- Retornos no finitos: 0.
- 488 fechas contienen 7 barras.
- 8 fechas contienen 4 barras.

### 2.1 Retornos intradía

Se identificaron 2.952 variaciones intradía.

- Mínimo: -1,7825%, 2025-04-08 13:00.
- Máximo: +6,8254%, 2025-04-09 14:00.

Otros movimientos intradía destacados:
- -1,7527%, 2024-12-18 16:00.
- -1,7275%, 2025-11-20 12:00.
- +2,6030%, 2025-04-09 16:00.

El movimiento de +6,8254% requiere verificación prioritaria de la secuencia de precios, timestamps y fuente. No se clasifica todavía como error ni se elimina.

### 2.2 Retornos entre sesiones

Se identificaron 495 variaciones entre sesiones.

- Mínimo: -3,5509%, 2025-04-03 10:00.
- Máximo: +3,5644%, 2025-04-08 10:00.
- Otros extremos: -2,9229% el 2025-04-10 y -2,8455% el 2025-04-04.

Estos retornos mezclan el movimiento entre el último precio de una sesión y la primera observación de la siguiente. No deben interpretarse como retornos horarios.

### 2.3 Fechas con cuatro barras

Se encontraron cuatro observaciones por fecha en:

- 2024-02-19
- 2024-09-02
- 2024-11-28
- 2025-01-20
- 2025-05-26
- 2025-06-19
- 2025-07-04
- 2025-11-27

Las ocho fechas coinciden con festivos bursátiles estadounidenses identificados en la revisión inicial, pero contienen registros SPX de 10:00 a 13:00.

**WARNING:** verificar procedencia, calendario, zona horaria y significado de estas observaciones. No asumir que son sesiones regulares ni eliminarlas automáticamente.

## 3. Opciones: calidad de cotizaciones

- 3.560 observaciones.
- 20 contratos únicos.
- 0 claves duplicadas por fecha, vencimiento, strike y tipo.
- Tipos: 1.812 puts y 1.748 calls.
- 0 spreads cruzados.
- 0 mids fuera del spread.
- 0 mids no positivos.

### 3.1 Bid cero

Se identificaron 13 observaciones con bid igual a cero y ask positivo.

Se mantienen en el conjunto original. Su representatividad y efecto sobre la IV deben investigarse.

### 3.2 Spreads relativos

| Umbral | Observaciones |
|---|---:|
| Superior a 10% | 206 |
| Superior a 25% | 76 |
| Superior a 50% | 40 |
| Superior a 100% | 24 |

- Media: 4,4076%.
- Mediana: 1,7259%.
- Percentil 90: 6,2144%.
- Percentil 95: 11,1111%.
- Percentil 99: 63,8487%.
- Máximo: 208,3333%.

La media está afectada por una cola de spreads muy amplios; por eso se conservarán mediana y percentiles en el análisis.

Caso prioritario:
- 2024-02-12, call, vencimiento 2024-12-20, strike 5000.
- Bid: 11,10; ask: 746,50; mid: 378,80.
- Spread relativo: aproximadamente 194,14%.

Debe investigarse esta cotización y su efecto sobre la valoración. No se declara inválida sin evidencia adicional.

## 4. T-Bill: disponibilidad y as-of

- Periodo: 2024-01-02 a 2025-12-31.
- 502 observaciones.
- Sin ausentes ni fechas duplicadas.
- Tasas entre 3,522% y 5,255%.
- No se detectaron tasas negativas ni iguales a cero.

Cobertura as-of de las 496 fechas SPX:
- 488 fechas con observación T-Bill de la misma fecha.
- 4 fechas con antigüedad de un día.
- 4 fechas con antigüedad de tres días.
- Antigüedad máxima: tres días.
- Fechas sin observación anterior: cero.

El uso de la última observación disponible en o antes de cada fecha es compatible con el control de look-ahead, sujeto a conservar el orden cronológico y el comportamiento as-of del motor.

## 5. Cartera y frontera temporal

La cartera contiene 20 posiciones, 10 largas y 10 cortas según el signo de contratos.

En el inicio de validación (2025-06-25) hay **4 posiciones activas**:

- Dos iniciadas el 2025-06-20, con vencimiento 2025-09-19.
- Dos iniciadas el 2024-12-20, con vencimiento 2025-12-19.

Además, dos posiciones nuevas comienzan el 2025-09-19.

El último dato de mercado es 2025-12-18. Cuatro posiciones tienen vencimiento 2025-12-19, posterior al último dato disponible.

**WARNING:** la exposición terminal está censurada por el final de la muestra. Debe marcarse a mercado al último dato disponible, sin inventar precios de vencimiento ni presentarla como liquidada.

## 6. Decisiones y acciones pendientes

1. Mantener todos los CSV originales sin modificaciones.
2. No excluir observaciones únicamente por ser extremas.
3. Separar retornos intradía y entre sesiones en los diagnósticos.
4. Investigar el salto intradía de +6,8254% del 2025-04-09.
5. Investigar los registros SPX en las ocho fechas festivas.
6. Analizar cotizaciones de opciones con bid cero y spreads amplios.
7. Investigar especialmente la call strike 5000 del 2024-02-12.
8. Mantener la metodología T-Bill as-of y comprobar ausencia de look-ahead.
9. Mantener continuidad de las cuatro posiciones activas en la frontera de validación.
10. Documentar la censura de las cuatro posiciones con vencimiento posterior al último dato.

## 7. Estado de la auditoría

**PASS:** lectura de archivos, integridad estructural y separación temporal.

**WARNING:** movimientos extremos, calendario SPX, cotizaciones de opciones amplias y exposición terminal requieren investigación.

Esta auditoría no autoriza todavía exclusiones, ajustes, interpolaciones ni sustituciones de datos.


## 7. Revisión focalizada de anomalías

### 7.1 SPX — 9 de abril de 2025

La barra de las 14:00 registra 5,377.42 frente a 5,033.84 a las 13:00: retorno intradía de +6.8254%. La secuencia anterior y posterior es temporalmente continua. Este comportamiento no basta para declarar un error de datos. Se mantiene la observación original y queda pendiente verificar la fuente, la zona horaria y la construcción de las barras horarias.

### 7.2 Opciones — call 5000, vencimiento 20-dic-2024

El 12-feb-2024 se observa bid 11.10, ask 746.50 y mid 378.80. El mid coincide con el punto medio aritmético y está próximo al mid del día anterior (381.20), pero el spread absoluto de 735.40 es extraordinario. Se clasifica como cotización sospechosa, posiblemente afectada por uno de sus lados. No se corrige ni excluye sin evidencia externa.

### 7.3 Decisión metodológica

- Conservar los datos originales.
- No winsorizar, suavizar ni eliminar automáticamente retornos o cotizaciones extremas.
- No sustituir bid/ask/mid por interpolaciones.
- Investigar la procedencia y el significado de las observaciones antes de definir reglas de calidad.
- Cualquier regla de exclusión futura deberá ser explícita, reproducible y aplicada sin utilizar resultados de validación para elegir parámetros.

## 8. Procedencia declarada y discrepancia de calendario

La celda Markdown 1 del notebook oficial describe las barras SPX como datos de sesión regular NYSE (10:00–16:00 ET) y las cotizaciones de opciones como precios reales de cierre diario. También identifica el T-Bill a tres meses como tipo libre de riesgo diario.

No se identifica proveedor ni fuente original de descarga.

Las ocho fechas festivas con cuatro barras (10:00–13:00 ET) son incompatibles con la descripción de sesión regular en esas jornadas. Se clasifican como **WARNING pendiente de investigación**, no como datos erróneos confirmados. Se conservan sin modificación.

La declaración de precios reales no elimina la necesidad de validar cotizaciones sospechosas ni permite identificar por sí sola el proveedor.

## 9. Contraste externo

El calendario oficial NYSE Group / ICE confirma que las ocho fechas con cuatro barras corresponden a cierres completos del mercado de acciones. La presencia de barras de 10:00 a 13:00 ET contradice la descripción del notebook oficial. Se conserva la información original; no se eliminan filas ni se altera el CSV.

El episodio del 2025-04-09 tiene respaldo histórico como jornada de movimiento extraordinario: Reuters reportó una subida diaria del S&P 500 del 9,52% y una presentación basada en FactSet muestra un gran recorrido intradía. Esto no valida por sí mismo el precio horario específico del archivo.

Fuentes externas consultadas:
- NYSE Group / ICE: calendario 2024–2026, https://ir.theice.com/press/news-details/2023/NYSE-Group-Announces-2024-2025-and-2026-Holiday-and-Early-Closings-Calendar/default.aspx
- NYSE / ICE: calendario 2025, https://www.nyse.com/publicdocs/ICE_NYSE_2025_Yearly_Trading_Calendar.pdf
- Reuters: https://www.reuters.com/markets/global-markets-wrapup-1pix-2025-04-09/
- Presentación con gráfico intradía y atribución a FactSet: https://www.kopernikglobal.com/wp-content/uploads/2025/04/Q1-2025-Quarterly-Call-FINAL.pdf
