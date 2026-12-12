"""Estrategia S1: cobertura Delta con IV de mercado observable."""

from math import isfinite


def make_market_iv_strategy(
    griegas_fn,
    multiplier=100.0,
    fallback_iv=0.18,
):
    """
    Crea una estrategia Delta que utiliza IV observada al cierre.

    Las claves de ivs_mercado son:
        (vencimiento, strike, tipo)

    Cuando no existe una IV observada y resoluble para un contrato,
    utiliza fallback_iv. El valor predeterminado es el 18% de B0.

    La estrategia mantiene la posición durante las barras intradía.
    """

    if not callable(griegas_fn):
        raise TypeError("griegas_fn debe ser invocable.")

    multiplier = float(multiplier)
    fallback_iv = float(fallback_iv)

    if not isfinite(multiplier) or multiplier <= 0:
        raise ValueError("multiplier debe ser positivo y finito.")

    if not isfinite(fallback_iv) or fallback_iv <= 0:
        raise ValueError("fallback_iv debe ser positiva y finita.")

    def strategy(estado):
        current = float(estado["pos_actual"])

        if not isfinite(current):
            raise ValueError("La posición actual debe ser finita.")

        # No se recalcula ni opera durante las barras intradía.
        if not estado["es_cierre"]:
            return current

        S = float(estado["spot"])
        r = float(estado["r"])
        q = float(estado["q"])
        fecha = estado["fecha"]

        if not all(isfinite(x) for x in (S, r, q)):
            raise ValueError("Spot, r y q deben ser finitos.")

        ivs_mercado = estado.get("ivs_mercado", {})
        delta_cartera = 0.0

        for p in estado["cartera_activa"].itertuples(index=False):
            T = (p.vencimiento - fecha).days / 365.0

            if T <= 0:
                continue

            key = (p.vencimiento, p.strike, p.tipo)
            sigma = ivs_mercado.get(key, fallback_iv)

            try:
                sigma = float(sigma)
            except (TypeError, ValueError):
                sigma = fallback_iv

            if not isfinite(sigma) or sigma <= 0:
                sigma = fallback_iv

            delta = griegas_fn(
                S,
                float(p.strike),
                T,
                r,
                q,
                sigma,
                p.tipo,
            )["delta"]

            if not isfinite(float(delta)):
                raise ValueError(f"Delta no finita para {key}.")

            delta_cartera += (
                float(p.contratos) * multiplier * float(delta)
            )

        return -delta_cartera

    strategy.fallback_iv = fallback_iv
    strategy.multiplier = multiplier
    return strategy
