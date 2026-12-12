from pathlib import Path
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[5]
RESEARCH = Path(__file__).resolve().parents[0].parent
ENGINE_DIR = RESEARCH / "engine"
DATA_DIR = ROOT / "practicaDerivados" / "practica" / "datos"
OUTPUT_DIR = RESEARCH / "results" / "daily_series"

sys.path.insert(0, str(ENGINE_DIR))

from instrumented_engine import (
    cargar_datos,
    evaluar_estrategia,
    griegas,
)

from reference_strategies import baseline_bs

from market_iv_strategy import make_market_iv_strategy


def export_strategy(name, strategy, data):
    print(f"\nEjecutando {name}...")

    results, metrics = evaluar_estrategia(strategy, data)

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
        raise ValueError(
            f"{name}: faltan columnas {sorted(missing)}"
        )

    if len(results) != 496:
        raise ValueError(
            f"{name}: se esperaban 496 sesiones; "
            f"se encontraron {len(results)}"
        )

    if results.index.has_duplicates:
        raise ValueError(f"{name}: fechas duplicadas")

    if not results.index.is_monotonic_increasing:
        raise ValueError(f"{name}: fechas fuera de orden")

    if not np.isfinite(results[required].to_numpy()).all():
        raise ValueError(f"{name}: existen valores no finitos")

    results = results.copy()
    results.index = pd.to_datetime(results.index)
    results.index.name = "fecha"

    expected_first = pd.Timestamp("2024-01-02")
    expected_last = pd.Timestamp("2025-12-18")

    if results.index[0] != expected_first:
        raise ValueError("Fecha inicial inesperada")

    if results.index[-1] != expected_last:
        raise ValueError("Fecha final inesperada")

    output_file = OUTPUT_DIR / f"{name}_daily.csv"

    if output_file.exists():
        raise FileExistsError(
            f"El archivo ya existe y no se sobrescribirá: {output_file}"
        )

    results.to_csv(output_file, index=True)

    print(f"Archivo: {output_file}")
    print(f"Sesiones: {len(results)}")
    print(f"Primera fecha: {results.index[0].date()}")
    print(f"Última fecha: {results.index[-1].date()}")

    return metrics


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    files = [
        OUTPUT_DIR / "B0_daily.csv",
        OUTPUT_DIR / "S1_daily.csv",
        OUTPUT_DIR / "reference_metrics.csv",
    ]

    existing = [str(p) for p in files if p.exists()]
    if existing:
        raise FileExistsError(
            "No se sobrescribirán resultados existentes:\n"
            + "\n".join(existing)
        )

    print("Cargando datos originales...")
    data = cargar_datos(str(DATA_DIR))

    print("Datos cargados.")
    print(f"SPX horario: {len(data['spx_h'])} barras")
    print(f"Opciones diarias: {len(data['opt_d'])} observaciones")
    print(f"Opciones cartera: {len(data['cartera'])} posiciones")

    b0_metrics = export_strategy(
        "B0",
        baseline_bs,
        data,
    )

    s1_strategy = make_market_iv_strategy(
        griegas_fn=griegas,
        multiplier=100.0,
        fallback_iv=0.18,
    )

    s1_metrics = export_strategy(
        "S1",
        s1_strategy,
        data,
    )

    summary = pd.DataFrame(
        [
            {"Estrategia": "B0", **b0_metrics},
            {"Estrategia": "S1", **s1_metrics},
        ]
    )

    summary.to_csv(
        OUTPUT_DIR / "reference_metrics.csv",
        index=False,
    )

    print("\n=== MÉTRICAS DE CONTROL ===")
    print(summary.to_string(index=False))

    print("\n=== EXTRACCIÓN COMPLETADA ===")
    print(f"Resultados: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
