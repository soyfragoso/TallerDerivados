from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SERIES = ROOT / "results" / "daily_series"
OUTPUT = ROOT / "results" / "development"

DEV_END = pd.Timestamp("2025-06-24")
WINDOW = 20

OUTPUT.mkdir(parents=True, exist_ok=True)

# Cargar series diarias
b0 = pd.read_csv(SERIES / "B0_daily.csv", parse_dates=["fecha"])
s1 = pd.read_csv(SERIES / "S1_daily.csv", parse_dates=["fecha"])

for df in (b0, s1):
    df.set_index("fecha", inplace=True)

if not b0.index.equals(s1.index):
    raise ValueError("B0 y S1 no tienen las mismas fechas.")

# Calcular volatilidad close-to-close, usando únicamente
# información conocida hasta la sesión anterior.
spot = b0["spot"].astype(float)
returns = np.log(spot / spot.shift(1))

volatility = (
    returns
    .rolling(WINDOW, min_periods=WINDOW)
    .std(ddof=1)
    * np.sqrt(252)
).shift(1)

vol = pd.DataFrame({
    "volatilidad_20d_lag1": volatility
})

development = vol.loc[:DEV_END].dropna()

if len(development) < 30:
    raise ValueError("Insuficientes observaciones para clasificar regímenes.")

q1 = float(development["volatilidad_20d_lag1"].quantile(1 / 3))
q2 = float(development["volatilidad_20d_lag1"].quantile(2 / 3))

if not q1 < q2:
    raise ValueError("Los umbrales de volatilidad no son crecientes.")

# Clasificar todas las fechas con umbrales fijados en desarrollo.
regimes = pd.cut(
    vol["volatilidad_20d_lag1"],
    bins=[-np.inf, q1, q2, np.inf],
    labels=["Baja", "Media", "Alta"],
    right=True,
)

# Exportar la señal de volatilidad y régimen.
signal = vol.copy()
signal["regimen"] = regimes
signal.to_csv(OUTPUT / "volatility_regime_signal.csv")

print("=== UMBRALES DE DESARROLLO ===")
print(f"Ventana: {WINDOW} sesiones")
print(f"Tercil inferior: {q1:.6%}")
print(f"Tercil superior: {q2:.6%}")
print(f"Observaciones válidas en desarrollo: {len(development)}")

# Construir una tabla diaria conjunta.
frames = []

for name, df in [("B0", b0), ("S1", s1)]:
    part = df[
        ["pnl_diario", "costes_dia", "turnover_dia", "pos_spx"]
    ].copy()

    part["estrategia"] = name
    frames.append(part.reset_index())

daily = pd.concat(frames, ignore_index=True)
daily = daily.merge(
    signal.reset_index(),
    on="fecha",
    how="left",
    validate="many_to_one",
)

# Solo desarrollo. Se excluyen fechas sin señal de volatilidad.
daily_dev = daily[
    (daily["fecha"] <= DEV_END)
    & daily["regimen"].notna()
].copy()

if daily_dev.empty:
    raise ValueError("No hay observaciones clasificadas en desarrollo.")

# Métricas por estrategia y régimen.
rows = []

for (strategy, regime), group in daily_dev.groupby(
    ["estrategia", "regimen"], observed=True
):
    pnl = group["pnl_diario"].astype(float)
    costs = float(group["costes_dia"].sum())
    turnover = float(group["turnover_dia"].sum())
    n = len(group)

    std = float(pnl.std(ddof=0))
    annual_error = std * np.sqrt(252) + costs * 252 / n

    rows.append({
        "Estrategia": strategy,
        "Régimen": str(regime),
        "Sesiones": n,
        "Volatilidad media señal": group[
            "volatilidad_20d_lag1"
        ].mean(),
        "Volatilidad mediana señal": group[
            "volatilidad_20d_lag1"
        ].median(),
        "Std P&L diario ($)": std,
        "Error anual ($)": annual_error,
        "P&L acumulado en régimen ($)": float(pnl.sum()),
        "P&L diario medio ($)": float(pnl.mean()),
        "Costes ($)": costs,
        "Turnover ($)": turnover,
        "Posición SPX media absoluta": float(
            group["pos_spx"].abs().mean()
        ),
        "Posición SPX mediana absoluta": float(
            group["pos_spx"].abs().median()
        ),
    })

summary = pd.DataFrame(rows)

summary.to_csv(
    OUTPUT / "regime_strategy_metrics.csv",
    index=False,
)

counts = (
    daily_dev[daily_dev["estrategia"] == "B0"]
    .groupby("regimen", observed=True)
    .agg(
        sesiones=("fecha", "count"),
        volatilidad_media=("volatilidad_20d_lag1", "mean"),
        volatilidad_min=("volatilidad_20d_lag1", "min"),
        volatilidad_max=("volatilidad_20d_lag1", "max"),
    )
    .reset_index()
)

counts.to_csv(
    OUTPUT / "regime_observation_counts.csv",
    index=False,
)

print("\n=== SESIONES POR RÉGIMEN ===")
print(counts.to_string(index=False))

print("\n=== MÉTRICAS POR ESTRATEGIA Y RÉGIMEN ===")
print(summary.to_string(index=False))

print("\n=== ARCHIVOS GENERADOS ===")
print(OUTPUT / "volatility_regime_signal.csv")
print(OUTPUT / "regime_strategy_metrics.csv")
print(OUTPUT / "regime_observation_counts.csv")
