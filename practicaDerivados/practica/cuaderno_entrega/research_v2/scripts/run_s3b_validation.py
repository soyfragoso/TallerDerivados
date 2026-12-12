from pathlib import Path
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[5]
RESEARCH = Path(__file__).resolve().parents[1]
ENGINE_DIR = RESEARCH / "engine"
DATA_DIR = ROOT / "practicaDerivados" / "practica" / "datos"

VALIDATION_DIR = RESEARCH / "results" / "validation"
SERIES_DIR = RESEARCH / "results" / "daily_series"

DEV_START = pd.Timestamp("2024-01-02")
DEV_END = pd.Timestamp("2025-06-24")
VALIDATION_START = pd.Timestamp("2025-06-25")
VALIDATION_END = pd.Timestamp("2025-12-18")

LOWER_THRESHOLD = 0.11175192
UPPER_THRESHOLD = 0.14328935
BANDS = {"Baja": 100.0, "Media": 50.0, "Alta": 0.0}

EXPECTED_TOTAL_SESSIONS = 496
EXPECTED_VALIDATION_SESSIONS = 124
EXPECTED_VALIDATION_CHANGES = 124

OUTPUT_METRICS = VALIDATION_DIR / "s3b_validation_metrics.csv"
OUTPUT_PATH = SERIES_DIR / "S3B_validation_path.csv"


sys.path.insert(0, str(ENGINE_DIR))

from instrumented_engine import cargar_datos, evaluar_estrategia, griegas
from market_iv_strategy import make_market_iv_strategy
from adaptive_band_strategy import make_adaptive_band_strategy
from segment_metrics import calculate_segment_metrics


def require_new_files(paths):
    existing = [str(path) for path in paths if path.exists()]
    if existing:
        raise FileExistsError(
            "Se cancela para no sobrescribir archivos existentes:\n"
            + "\n".join(existing)
        )


def load_baseline_error():
    path = VALIDATION_DIR / "baseline_metrics.csv"
    if not path.exists():
        raise FileNotFoundError(f"No existe el baseline: {path}")

    baseline = pd.read_csv(path)

    if len(baseline) != 1:
        raise ValueError("El baseline debe contener exactamente una fila.")

    row = baseline.iloc[0]

    expected = {
        "Fecha inicio": VALIDATION_START.date().isoformat(),
        "Fecha ancla": DEV_END.date().isoformat(),
        "Fecha final": VALIDATION_END.date().isoformat(),
        "Observaciones EOD": EXPECTED_VALIDATION_SESSIONS,
        "Cambios diarios": EXPECTED_VALIDATION_CHANGES,
    }

    for column, value in expected.items():
        actual = row[column]
        if isinstance(value, int):
            if int(actual) != value:
                raise ValueError(f"Baseline inesperado en {column}: {actual}")
        elif str(actual) != value:
            raise ValueError(f"Baseline inesperado en {column}: {actual}")

    error = float(row["Error anual ($)"])
    if not np.isfinite(error) or error <= 0:
        raise ValueError("El error del baseline no es válido.")

    return error


def validate_full_path(results):
    required = [
        "spot",
        "mtm_opt",
        "pos_spx",
        "caja",
        "valor_total",
        "costes_dia",
        "turnover_dia",
        "pnl_acum",
        "pnl_diario",
    ]

    missing = set(required).difference(results.columns)
    if missing:
        raise ValueError(f"Faltan columnas del motor: {sorted(missing)}")

    results = results.copy()
    results.index = pd.to_datetime(results.index)
    results.index.name = "fecha"

    if len(results) != EXPECTED_TOTAL_SESSIONS:
        raise ValueError(
            f"Se esperaban {EXPECTED_TOTAL_SESSIONS} sesiones; "
            f"se encontraron {len(results)}."
        )

    if results.index.has_duplicates:
        raise ValueError("Hay fechas EOD duplicadas.")

    if not results.index.is_monotonic_increasing:
        raise ValueError("Las fechas EOD no están ordenadas.")

    if results.index[0] != DEV_START:
        raise ValueError(f"Inicio inesperado: {results.index[0]}")

    if results.index[-1] != VALIDATION_END:
        raise ValueError(f"Final inesperado: {results.index[-1]}")

    values = results[required].to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("La trayectoria contiene valores no finitos.")

    if DEV_END not in results.index:
        raise ValueError("Falta el cierre ancla del 24-06-2025.")

    validation = results.loc[VALIDATION_START:VALIDATION_END]
    if len(validation) != EXPECTED_VALIDATION_SESSIONS:
        raise ValueError("El periodo de validación no contiene 124 sesiones.")

    return results


def main():
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    SERIES_DIR.mkdir(parents=True, exist_ok=True)

    require_new_files([OUTPUT_METRICS, OUTPUT_PATH])
    baseline_error = load_baseline_error()

    print("Cargando datos originales...")
    data = cargar_datos(str(DATA_DIR))

    print("Construyendo estrategia S1 con IV observada...")
    s1 = make_market_iv_strategy(
        griegas_fn=griegas,
        multiplier=100.0,
        fallback_iv=0.18,
    )

    print("Construyendo S3-B con parámetros congelados...")
    strategy = make_adaptive_band_strategy(
        target_strategy=s1,
        lower_threshold=LOWER_THRESHOLD,
        upper_threshold=UPPER_THRESHOLD,
        bands=BANDS,
    )

    print("\nEjecutando una única trayectoria continua de 496 sesiones...")
    results, engine_metrics = evaluar_estrategia(strategy, data)
    results = validate_full_path(results)

    print("PASS: 496 sesiones completas y cronológicas.")
    print("PASS: desarrollo y validación forman una trayectoria continua.")

    metrics = calculate_segment_metrics(
        results=results,
        start_date=VALIDATION_START,
        end_date=VALIDATION_END,
        anchor_date=DEV_END,
        expected_changes=EXPECTED_VALIDATION_CHANGES,
    )

    validation_slice = results.loc[VALIDATION_START:VALIDATION_END]

    costs_validation = float(validation_slice["costes_dia"].sum())
    turnover_validation = float(validation_slice["turnover_dia"].sum())

    if not np.isclose(
        float(results["costes_dia"].sum()),
        float(engine_metrics["Costes ($)"]),
        rtol=1e-10,
        atol=1e-6,
    ):
        raise AssertionError("Los costes diarios no concilian con el motor.")

    if not np.isclose(
        costs_validation,
        float(metrics["Costes ($)"]),
        rtol=1e-10,
        atol=1e-6,
    ):
        raise AssertionError("Los costes de validación no concilian.")

    if not np.isclose(
        turnover_validation,
        float(metrics["Turnover ($)"]),
        rtol=1e-10,
        atol=1e-6,
    ):
        raise AssertionError("El turnover de validación no concilia.")

    strategy_error = float(metrics["Error anual ($)"])
    improvement = 100.0 * (1.0 - strategy_error / baseline_error)
    effectiveness_m = max(
        0.0,
        10.0 * (1.0 - strategy_error / baseline_error),
    )

    output = {
        "Estrategia": "S3-B - Adaptive Band 100/50/0",
        **metrics,
        "Baseline error anual ($)": baseline_error,
        "Mejora error vs baseline (%)": improvement,
        "M": effectiveness_m,
        "Umbral inferior": LOWER_THRESHOLD,
        "Umbral superior": UPPER_THRESHOLD,
        "Banda baja": BANDS["Baja"],
        "Banda media": BANDS["Media"],
        "Banda alta": BANDS["Alta"],
        "Costes conciliados": True,
        "Turnover conciliado": True,
        "Trayectoria continua": True,
        "Validación retrospectiva": True,
    }

    # Ancla del 24 de junio + 124 cierres del periodo de validación.
    validation_path = results.loc[DEV_END:VALIDATION_END].copy()

    if len(validation_path) != EXPECTED_VALIDATION_SESSIONS + 1:
        raise ValueError("La serie exportada debe contener 125 filas.")

    # Solo se escriben los dos archivos nuevos, nunca se sobreescriben.
    validation_path.to_csv(OUTPUT_PATH)
    pd.DataFrame([output]).to_csv(OUTPUT_METRICS, index=False)

    print("\n=== RESULTADOS S3-B: VALIDACIÓN ===")
    for key, value in output.items():
        print(f"{key}: {value}")

    print("\n=== ARCHIVOS GENERADOS ===")
    print(OUTPUT_METRICS)
    print(OUTPUT_PATH)

    print("\nPASS: parámetros S3-B congelados.")
    print("PASS: baseline del mismo periodo.")
    print("PASS: costes y turnover conciliados.")
    print("PASS: ancla y 124 cambios diarios verificados.")


if __name__ == "__main__":
    main()
