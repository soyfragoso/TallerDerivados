"""Ejecuta candidatos S3 con selección exclusiva en desarrollo."""

from pathlib import Path
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[5]
RESEARCH = Path(__file__).resolve().parents[1]
ENGINE_DIR = RESEARCH / "engine"
DATA_DIR = ROOT / "practicaDerivados" / "practica" / "datos"

DEV_DIR = RESEARCH / "results" / "development"
SERIES_DIR = RESEARCH / "results" / "daily_series"

DEV_START = pd.Timestamp("2024-01-02")
DEV_END = pd.Timestamp("2025-06-24")
ANCHOR_DATE = pd.Timestamp("2024-01-02")
EXPECTED_CHANGES = 371

LOWER_THRESHOLD = 0.11175192
UPPER_THRESHOLD = 0.14328935

CANDIDATES = {
    "S3-A": {"Baja": 50, "Media": 50, "Alta": 0},
    "S3-B": {"Baja": 100, "Media": 50, "Alta": 0},
}

sys.path.insert(0, str(ENGINE_DIR))

from instrumented_engine import (
    cargar_datos,
    evaluar_estrategia,
    griegas,
)
from market_iv_strategy import make_market_iv_strategy
from adaptive_band_strategy import make_adaptive_band_strategy
from segment_metrics import calculate_segment_metrics


def require_new_files(paths):
    existing = [str(path) for path in paths if path.exists()]
    if existing:
        raise FileExistsError(
            "No se sobrescribirán archivos existentes:\n"
            + "\n".join(existing)
        )


def validate_daily_results(name, results):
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
        raise ValueError(f"{name}: faltan columnas {sorted(missing)}")

    results = results.copy()
    results.index = pd.to_datetime(results.index)
    results.index.name = "fecha"

    if len(results) != 496:
        raise ValueError(f"{name}: se esperaban 496 sesiones.")

    if results.index.has_duplicates:
        raise ValueError(f"{name}: existen fechas duplicadas.")

    if not results.index.is_monotonic_increasing:
        raise ValueError(f"{name}: fechas fuera de orden.")

    if results.index[0] != DEV_START:
        raise ValueError(f"{name}: fecha inicial inesperada.")

    if results.index[-1] != pd.Timestamp("2025-12-18"):
        raise ValueError(f"{name}: fecha final inesperada.")

    if not np.isfinite(results[required].to_numpy(dtype=float)).all():
        raise ValueError(f"{name}: hay valores no finitos.")

    return results


def calculate_development_metrics(results):
    return calculate_segment_metrics(
        results=results,
        start_date=DEV_START,
        end_date=DEV_END,
        anchor_date=ANCHOR_DATE,
        expected_changes=EXPECTED_CHANGES,
    )


def regime_metrics(name, results, signal):
    daily = results[
        ["pnl_diario", "costes_dia", "turnover_dia", "pos_spx"]
    ].copy()

    daily = daily.reset_index()
    daily["fecha"] = pd.to_datetime(daily["fecha"])

    merged = daily.merge(
        signal[["regimen", "volatilidad_20d_lag1"]],
        left_on="fecha",
        right_index=True,
        how="left",
        validate="one_to_one",
    )

    merged = merged[
        (merged["fecha"] <= DEV_END)
        & merged["regimen"].notna()
    ].copy()

    rows = []

    for regime, group in merged.groupby("regimen", observed=True):
        pnl = group["pnl_diario"].astype(float)
        n = len(group)

        if n == 0:
            continue

        std = float(pnl.std(ddof=0))
        costs = float(group["costes_dia"].sum())

        rows.append({
            "Estrategia": name,
            "Régimen": str(regime),
            "Sesiones": n,
            "Volatilidad media señal": float(
                group["volatilidad_20d_lag1"].mean()
            ),
            "Std P&L diario ($)": std,
            "Error anual ($)": (
                std * np.sqrt(252) + costs * 252 / n
            ),
            "P&L acumulado en régimen ($)": float(pnl.sum()),
            "P&L diario medio ($)": float(pnl.mean()),
            "Costes ($)": costs,
            "Turnover ($)": float(group["turnover_dia"].sum()),
            "Posición SPX media absoluta": float(
                group["pos_spx"].abs().mean()
            ),
        })

    return rows


def main():
    DEV_DIR.mkdir(parents=True, exist_ok=True)
    SERIES_DIR.mkdir(parents=True, exist_ok=True)

    signal_path = DEV_DIR / "volatility_regime_signal.csv"

    if not signal_path.exists():
        raise FileNotFoundError(
            f"No se encuentra la señal de regímenes: {signal_path}"
        )

    output_paths = [
        DEV_DIR / "s3_adaptive_band_comparison.csv",
        DEV_DIR / "s3_regime_strategy_metrics.csv",
        SERIES_DIR / "S3A_development_daily.csv",
        SERIES_DIR / "S3B_development_daily.csv",
    ]
    require_new_files(output_paths)

    signal = pd.read_csv(
        signal_path,
        parse_dates=["fecha"],
        index_col="fecha",
    )
    signal.index = pd.to_datetime(signal.index)

    if not {"regimen", "volatilidad_20d_lag1"}.issubset(signal.columns):
        raise ValueError("El CSV de regímenes no tiene las columnas esperadas.")

    if signal.index.has_duplicates:
        raise ValueError("La señal de regímenes tiene fechas duplicadas.")

    print("Cargando datos originales...")
    data = cargar_datos(str(DATA_DIR))

    print("Construyendo objetivo S1...")
    s1 = make_market_iv_strategy(
        griegas_fn=griegas,
        multiplier=100.0,
        fallback_iv=0.18,
    )

    # Control de paridad: bandas cero deben reproducir S1 exactamente.
    print("\nEjecutando control S3 con bandas cero...")
    zero_band = make_adaptive_band_strategy(
        target_strategy=s1,
        lower_threshold=LOWER_THRESHOLD,
        upper_threshold=UPPER_THRESHOLD,
        bands={"Baja": 0, "Media": 0, "Alta": 0},
    )
    zero_results, _ = evaluar_estrategia(zero_band, data)
    zero_results = validate_daily_results("S3-zero", zero_results)

    s1_results, _ = evaluar_estrategia(s1, data)
    s1_results = validate_daily_results("S1-control", s1_results)

    pd.testing.assert_frame_equal(
        zero_results,
        s1_results,
        check_exact=True,
        check_dtype=True,
        check_freq=False,
    )
    print("PASS: S3 con bandas cero reproduce S1 exactamente.")

    comparison_rows = []
    regime_rows = []

    for name, bands in CANDIDATES.items():
        print(f"\nEjecutando {name}: {bands}")

        strategy = make_adaptive_band_strategy(
            target_strategy=s1,
            lower_threshold=LOWER_THRESHOLD,
            upper_threshold=UPPER_THRESHOLD,
            bands=bands,
        )

        results, _ = evaluar_estrategia(strategy, data)
        results = validate_daily_results(name, results)

        metrics = calculate_development_metrics(results)

        comparison_rows.append({
            "Estrategia": name,
            "Umbral inferior": LOWER_THRESHOLD,
            "Umbral superior": UPPER_THRESHOLD,
            "Banda baja": bands["Baja"],
            "Banda media": bands["Media"],
            "Banda alta": bands["Alta"],
            **metrics,
        })

        regime_rows.extend(regime_metrics(name, results, signal))

        # Solo exportar la parte de desarrollo.
        development = results.loc[DEV_START:DEV_END].copy()

        if len(development) != 372:
            raise ValueError(
                f"{name}: se esperaban 372 filas EOD de desarrollo."
            )

        development.to_csv(
            SERIES_DIR / f"{'S3A' if name == 'S3-A' else 'S3B'}_development_daily.csv"
        )

        print(f"\n{name}: métricas de desarrollo")
        for key, value in metrics.items():
            print(f"  {key}: {value}")

    comparison = pd.DataFrame(comparison_rows)
    comparison.to_csv(output_paths[0], index=False)

    regimes = pd.DataFrame(regime_rows)
    regimes.to_csv(output_paths[1], index=False)

    print("\n=== COMPARACIÓN S3: SOLO DESARROLLO ===")
    print(comparison.to_string(index=False))

    print("\n=== S3 POR RÉGIMEN: SOLO DESARROLLO ===")
    print(regimes.to_string(index=False))

    print("\n=== ARCHIVOS NUEVOS ===")
    for path in output_paths:
        print(path)

    print("\nPASS: experimento S3 completado.")
    print("La validación no se ha utilizado para seleccionar parámetros.")


if __name__ == "__main__":
    main()
