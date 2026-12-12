"""Cálculo de métricas temporales sin reiniciar la cartera."""

import pandas as pd


TRADING_DAYS = 252


def calculate_segment_metrics(
    results: pd.DataFrame,
    start_date: str,
    end_date: str,
    anchor_date: str,
    expected_changes: int,
) -> dict:
    """
    Calcula métricas de un tramo usando un ancla EOD anterior o igual
    a su primera fecha.

    Los costes y turnover se acumulan desde start_date hasta end_date.
    Los cambios diarios se calculan desde anchor_date hasta end_date.
    """
    required = {
        "valor_total",
        "costes_dia",
        "turnover_dia",
    }
    missing = required.difference(results.columns)
    if missing:
        raise ValueError(f"Faltan columnas: {sorted(missing)}")

    if not isinstance(results.index, pd.DatetimeIndex):
        raise TypeError("El índice debe ser DatetimeIndex.")

    if not results.index.is_monotonic_increasing:
        raise ValueError("El índice debe estar ordenado cronológicamente.")

    if results.index.has_duplicates:
        raise ValueError("Hay fechas EOD duplicadas.")

    start = pd.Timestamp(start_date)
    end = pd.Timestamp(end_date)
    anchor = pd.Timestamp(anchor_date)

    if not anchor <= start <= end:
        raise ValueError("Fechas de ancla y tramo inconsistentes.")

    if anchor not in results.index:
        raise ValueError(f"No existe el cierre ancla: {anchor.date()}")

    segment = results.loc[start:end]
    path = results.loc[anchor:end]

    if segment.empty or path.empty:
        raise ValueError("El tramo solicitado está vacío.")

    if segment.index[0] != start or segment.index[-1] != end:
        raise ValueError("El tramo no contiene las fechas inicial y final.")

    if path.index[0] != anchor or path.index[-1] != end:
        raise ValueError("La trayectoria no contiene ancla y cierre final.")

    # Variaciones diarias desde el cierre ancla hasta el final del tramo.
    daily_changes = path["valor_total"].diff().dropna()

    if len(daily_changes) != expected_changes:
        raise ValueError(
            f"Se esperaban {expected_changes} cambios diarios; "
            f"se encontraron {len(daily_changes)}."
        )

    # P&L rebased: el valor del ancla equivale a cero.
    pnl_path = path["valor_total"] - path["valor_total"].iloc[0]
    drawdown = pnl_path - pnl_path.cummax()

    std_daily = float(daily_changes.std(ddof=0))
    costs = float(segment["costes_dia"].sum())
    turnover = float(segment["turnover_dia"].sum())
    n = len(daily_changes)

    annual_error = (
        std_daily * (TRADING_DAYS ** 0.5)
        + costs * TRADING_DAYS / n
    )

    return {
        "Fecha inicio": start.date().isoformat(),
        "Fecha ancla": anchor.date().isoformat(),
        "Fecha final": end.date().isoformat(),
        "Observaciones EOD": len(segment),
        "Cambios diarios": n,
        "Error anual ($)": annual_error,
        "Std diario ($)": std_daily,
        "P&L final ($)": float(pnl_path.iloc[-1]),
        "Max Drawdown ($)": float(drawdown.min()),
        "Costes ($)": costs,
        "Turnover ($)": turnover,
    }
