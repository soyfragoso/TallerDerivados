"""S3: bandas de no-rebalanceo adaptadas al régimen de volatilidad."""

from datetime import date, datetime
from math import isfinite, log, sqrt
from statistics import stdev

TRADING_DAYS = 252
VOLATILITY_WINDOW = 20
REGIMES = ("Baja", "Media", "Alta")


def _as_date(value):
    """Normaliza fechas y timestamps sin depender de pandas."""
    if hasattr(value, "date") and not isinstance(value, date):
        value = value.date()

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        return date.fromisoformat(value[:10])

    raise ValueError(f"Fecha no válida en historial: {value!r}")


def _lagged_realized_volatility(estado):
    """
    Calcula volatilidad usando exclusivamente sesiones anteriores
    a la fecha actual.

    Requiere 21 cierres anteriores para obtener 20 retornos.
    """
    current_date = _as_date(estado["fecha"])
    closes_by_date = {}

    for item in estado.get("historial_spot", []):
        try:
            timestamp, spot = item
            session_date = _as_date(timestamp)
            spot = float(spot)
        except (TypeError, ValueError, OverflowError):
            raise ValueError("Historial spot contiene datos no válidos.")

        if not isfinite(spot) or spot <= 0:
            raise ValueError(
                "Los cierres del SPX deben ser positivos y finitos."
            )

        if session_date < current_date:
            closes_by_date[session_date] = spot

    dates = sorted(closes_by_date)

    if len(dates) < VOLATILITY_WINDOW + 1:
        return None

    closes = [
        closes_by_date[d]
        for d in dates[-(VOLATILITY_WINDOW + 1):]
    ]

    returns = [
        log(closes[i] / closes[i - 1])
        for i in range(1, len(closes))
    ]

    return stdev(returns) * sqrt(TRADING_DAYS)


def make_adaptive_band_strategy(
    target_strategy,
    lower_threshold,
    upper_threshold,
    bands,
):
    """
    Crea S3 con umbrales y bandas congelados.

    bands:
        {"Baja": valor, "Media": valor, "Alta": valor}
    """
    if not callable(target_strategy):
        raise TypeError("target_strategy debe ser invocable.")

    lower_threshold = float(lower_threshold)
    upper_threshold = float(upper_threshold)

    if (
        not isfinite(lower_threshold)
        or not isfinite(upper_threshold)
        or lower_threshold <= 0
        or lower_threshold >= upper_threshold
    ):
        raise ValueError(
            "Los umbrales deben ser positivos, finitos y crecientes."
        )

    if set(bands) != set(REGIMES):
        raise ValueError(
            "bands debe definir exactamente Baja, Media y Alta."
        )

    validated_bands = {}

    for regime in REGIMES:
        band = float(bands[regime])

        if not isfinite(band) or band < 0:
            raise ValueError(f"Banda no válida para régimen {regime}.")

        validated_bands[regime] = band

    def strategy(estado):
        current = float(estado["pos_actual"])

        if not isfinite(current):
            raise ValueError("La posición actual debe ser finita.")

        if not estado["es_cierre"]:
            return current

        target = float(target_strategy(estado))

        if not isfinite(target):
            raise ValueError("La posición objetivo debe ser finita.")

        volatility = _lagged_realized_volatility(estado)

        if volatility is None:
            regime = None
            band = 0.0
        elif volatility <= lower_threshold:
            regime = "Baja"
            band = validated_bands["Baja"]
        elif volatility <= upper_threshold:
            regime = "Media"
            band = validated_bands["Media"]
        else:
            regime = "Alta"
            band = validated_bands["Alta"]

        if abs(target - current) > band:
            return target

        return current

    strategy.lower_threshold = lower_threshold
    strategy.upper_threshold = upper_threshold
    strategy.bands = validated_bands.copy()
    strategy.target_strategy = target_strategy

    return strategy
