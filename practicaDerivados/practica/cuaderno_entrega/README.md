# Cuaderno de entrega — Delta Hedging Challenge

Este directorio contiene los artefactos de investigación y entrega, separados del material original de la práctica.

## Estado

- [x] Guía maestra y plan de trabajo.
- [x] Notebook 01: auditoría descriptiva de datos.
- [ ] Notebook 00: control de ejecución y bitácora.
- [x] Notebook 02: diagnóstico de cartera, MTM y Greeks.
- [x] Reproducción del baseline oficial (ejecución guardada en `reports/baseline_execution/`).
- [ ] Investigación de estrategias.
- [ ] Validación robusta y resultados finales.

## Ejecución

1. Instalar dependencias desde `../requirements.txt`.
2. Abrir `01_data_intelligence.ipynb`.
3. Ejecutar todas las celdas desde el directorio `cuaderno_entrega` o desde la raíz del repositorio.
4. Revisar los informes generados en `reports/`.

El notebook lee los CSV desde `../datos/` y no los copia ni modifica. El notebook oficial `../practica_delta_hedging.ipynb` es referencia y permanece intacto.

## Criterio de evidencia

No se registrará un resultado como validado hasta que el código que lo genera, sus datos de entrada, parámetros y salida estén guardados y puedan reproducirse. La reproducción del baseline oficial sigue pendiente.


## Baseline oficial: procedimiento de reproducción

El baseline está definido en la celda oficial de evaluación del notebook original. Para obtener una ejecución reproducible sin sobrescribir el original:

```bash
cd practicaDerivados/practica
python -m pip install -r requirements.txt
jupyter nbconvert --to notebook --execute practica_delta_hedging.ipynb \
  --output practica_delta_hedging_baseline_run.ipynb \
  --output-dir cuaderno_entrega/reports/baseline_execution \
  --ExecutePreprocessor.timeout=300
```

Crea previamente el directorio de salida con `mkdir -p cuaderno_entrega/reports/baseline_execution`. La ejecución deja una copia con outputs dentro del cuaderno de entrega; el notebook fuente permanece intacto. La función de alumno incluida por defecto en el notebook devuelve la posición actual (sin operar); por tanto, la tabla de evaluación permite leer las referencias **Sin cubrir** y **Baseline BS**. El resultado debe guardarse en la bitácora antes de cambiar la función de estrategia. El notebook original no debe guardarse con outputs ni modificarse.


## Versionado del proyecto

Trabajaremos con dos hitos: **v0.1 — Research & Baseline** y **v1.0 — Final Delivery**. Los avances diarios se registrarán mediante commits descriptivos en la rama de investigación, sin crear versiones intermedias innecesarias.


## Registro de decisiones y panel de experimentos

- [Registro de decisiones](DECISION_LOG.md): hipótesis, motivaciones, evidencia, limitaciones y estado de cada decisión metodológica.
- [Panel de experimentos](03_experiment_dashboard.ipynb): consolida las tablas oficiales guardadas en los notebooks ejecutados y genera gráficos comparativos.
- Resultados consolidados: `reports/experiment_results.csv` (lo genera el panel al ejecutarse).

### Actualizar el panel

1. Ejecuta las estrategias experimentales y guarda sus notebooks con sufijo `_run.ipynb` dentro de `reports/experiments/`.
2. Abre `03_experiment_dashboard.ipynb` y ejecuta todas las celdas.
3. Revisa las métricas y gráficos; el panel no vuelve a ejecutar el motor ni modifica las estrategias.
4. Actualiza `DECISION_LOG.md` cuando cambie el estado de una hipótesis o se tome una decisión.

El panel extrae las filas de la tabla de evaluación oficial almacenada en HTML. Si un notebook no contiene esa tabla, lo informa y no inventa ni estima sus métricas.
