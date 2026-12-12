# Delta Hedging Challenge — Research Protocol v2

## 1. Objetivo

Desarrollar y evaluar una estrategia de delta hedging para minimizar
el error de cobertura definido por el motor oficial del ejercicio.

Objetivos secundarios:
- Controlar los costes de transacción.
- Analizar el P&L y el drawdown.
- Evitar confundir rentabilidad direccional con efectividad de cobertura.

La métrica oficial de error de cobertura será el criterio primario
de evaluación y selección.

## 2. Principio de independencia

Esta investigación comienza con un espacio de trabajo y un proceso
de evaluación nuevos.

Los resultados de ejecuciones exploratorias anteriores quedan
excluidos íntegramente:
- No se importarán sus métricas.
- No se utilizarán para elegir estrategias o parámetros.
- No se utilizarán para formular hipótesis preferentes.
- No aparecerán en los dashboards ni en el informe de resultados.

Se deja constancia de que existieron ejecuciones exploratorias
anteriores y que sus resultados llegaron a ser observados. Por tanto,
este reinicio es operativo y metodológico, pero no constituye un
experimento históricamente ciego.

## 3. Datos y restricciones

Los CSV originales permanecen en su ubicación original.
No se copiarán, modificarán ni redistribuirán.

El notebook oficial y sus celdas protegidas NO MODIFICAR
permanecerán intactos.

La implementación experimental del motor se mantendrá separada
del notebook oficial y deberá demostrar equivalencia antes de
utilizarse para comparar estrategias.

Toda decisión deberá basarse exclusivamente en información
disponible en el instante de decisión. No se permitirá look-ahead.

## 4. Separación temporal

La muestra contiene 496 fechas de mercado:

- Desarrollo: 372 fechas, 2024-01-02 a 2025-06-24.
- Validación: 124 fechas, 2025-06-25 a 2025-12-18.

La separación es cronológica, no aleatoria.

No se ejecutarán backtests independientes que reinicien la cartera
en la frontera temporal.

Cada estrategia se ejecutará una sola vez sobre la trayectoria
completa, manteniendo la continuidad del estado financiero y
del estado interno de la estrategia.

Los parámetros se seleccionarán exclusivamente con desarrollo.
La validación permanecerá reservada hasta congelar la estrategia.

## 5. Continuidad en la frontera

Al pasar del 24 al 25 de junio de 2025 se conservarán:
- Caja.
- Posición de cobertura en SPX.
- Opciones activas.
- Historial de precios disponible.
- Estado adaptativo de la estrategia, incluidas las IV estimadas.

No se liquidarán ni reiniciarán posiciones artificialmente.

Las posiciones abiertas antes de la frontera seguirán su curso
normal durante validación.

## 6. Métricas por segmento

Se calcularán métricas independientes para desarrollo y validación.

### Desarrollo
- Se utilizarán las variaciones diarias posteriores a la primera
  fecha de desarrollo.
- El P&L acumulado se medirá respecto al valor inicial del segmento.
- El drawdown se calculará desde ese valor inicial.

### Validación
- El ancla será el valor total de cartera al cierre del 24-06-2025.
- El primer P&L de validación será el cambio entre el cierre del
  24-06-2025 y el cierre del 25-06-2025.
- El P&L acumulado se rebajará respecto al ancla.
- El drawdown incluirá el ancla como punto inicial de valor cero.

### Error anualizado

Se conservará la convención oficial:

Error anualizado =
desviación estándar diaria * sqrt(252)
+ costes del segmento * 252 / número de variaciones diarias.

La desviación estándar utilizará ddof=0.

Se registrarán los costes por fecha para atribuirlos al segmento
correspondiente.

Se comprobará que la suma de costes diarios coincide con los
costes totales del motor.

### Efectividad M

Se calculará por separado en cada segmento, comparando la estrategia
con el baseline del mismo segmento:

M = 10 * max(0, 1 - error_estrategia / error_baseline)

No se comparará el error de validación con el baseline de desarrollo.

## 7. Motor experimental y equivalencia

Se construirá una copia experimental del motor oficial que permita
registrar costes y operaciones por fecha.

La lógica financiera original deberá conservarse.

Antes de experimentar:
- Se compararán los resultados del motor experimental y el oficial.
- Se comprobarán posiciones, caja, valoración y costes.
- Se investigarán todas las discrepancias.
- No se aceptará equivalencia por mera similitud visual o redondeo
  de métricas agregadas.

El motor oficial no se modificará.

## 8. Selección de estrategias

La selección se hará utilizando exclusivamente resultados de desarrollo.

Se documentarán:
- Hipótesis.
- Parámetros probados.
- Criterios de comparación.
- Resultados.
- Motivos de aceptación o descarte.

Una estrategia seleccionada deberá congelarse antes de ejecutar
la evaluación final de validación.

No se cambiarán parámetros después de observar los resultados
de validación para mejorar retrospectivamente su desempeño.

## 9. Limitaciones conocidas

La muestra de mercado termina el 18-12-2025, mientras que existen
opciones con vencimiento el 19-12-2025.

Por tanto, la exposición terminal que permanezca abierta al final
de los datos se considerará censurada y marcada a mercado.
No se inventarán precios de vencimiento ni se presentará esa
exposición como liquidada.

Ocho fechas de SPX tienen menos barras intradía que las demás.
Se conservarán y se investigará su tratamiento antes de decidir
si requieren alguna consideración adicional.

La tasa libre de riesgo se consultará mediante la última observación
disponible en o antes de cada fecha (as-of), sin utilizar datos futuros.

## 10. Criterio de interpretación

OK significa que una ejecución terminó correctamente.
WARNING significa que terminó, pero existe algo que revisar.

PASS significa que una comprobación técnica o metodológica pasó.
ERROR significa que una comprobación falló.

Una ejecución OK no demuestra que los resultados financieros sean
correctos. La validez requiere controles, equivalencia del motor
y evidencia reproducible.

## 11. Hitos

- v0.1 — Research & Baseline.
- v1.0 — Final Delivery.

Los avances intermedios se registrarán mediante commits descriptivos,
sin crear etiquetas de versión para cada experimento.
