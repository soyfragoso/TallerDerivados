# Cuaderno de entrega — Delta Hedging Challenge

Este directorio contiene los artefactos de investigación y entrega, separados del material original de la práctica.

## Estado

- [x] Guía maestra y plan de trabajo.
- [x] Notebook 01: auditoría descriptiva de datos.
- [ ] Notebook 00: control de ejecución y bitácora.
- [x] Notebook 02: diagnóstico de cartera, MTM y Greeks.
- [ ] Notebook 03: reproducción del baseline oficial (pendiente de ejecución en el entorno local).
- [ ] Notebook 04: investigación de estrategias.
- [ ] Notebook 05: validación robusta y resultados finales.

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
