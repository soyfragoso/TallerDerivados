# Instrumented engine

Base: `official_engine_snapshot.py`

SHA-256 base: `be252440cc484cda22958eff3b89b56320533a9f1a9535b5e35d018306886114`
SHA-256 instrumentado: `c5f9c9355f65a5846a54c10232c2f66543b43157977bd6302f38f5856f4e025b`

## Cambios autorizados

Solo se añadieron:
- Acumulación diaria de costes de transacción.
- Acumulación diaria de nominal negociado.
- Registro EOD de caja, posición, costes y turnover.

No se modificaron:
- Fórmulas financieras.
- Datos ni precios.
- Secuencia temporal.
- Ejecución de estrategias.
- Intereses, dividendos ni valoración.
- Métricas oficiales existentes.

La equivalencia debe demostrarse mediante la prueba de paridad.


## Extensión S1: IV observada

Se añadió al estado de la estrategia el campo `ivs_mercado`, con las
IV resueltas exclusivamente a partir de cotizaciones observadas del día.

- Las IV sintéticas utilizadas para valoración no se presentan como IV
  observadas.
- La valoración de opciones y el mecanismo de fallback del motor no cambian.
- Durante las barras intradía se conserva el último mapa EOD disponible.
- La estrategia S1 decide cómo utilizar las IV observadas y cuándo aplicar
  su fallback del 18%.
- No se modifican precios, fórmulas financieras, intereses, dividendos,
  costes, secuencia temporal ni métricas oficiales.

Esta extensión añade información al estado entregado a la estrategia;
no modifica la lógica de valoración del motor.
