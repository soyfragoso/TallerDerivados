"""Estrategia de cobertura diaria con banda de no-rebalanceo."""

from math import isfinite


def make_daily_band_strategy(band, target_strategy):
    """
    Crea una estrategia que solo rebalancea al cierre.

    band:
        Umbral absoluto en unidades de posición SPX.
    target_strategy:
        Función que calcula la posición objetivo (baseline_bs).
    """
    band = float(band)

    if not isfinite(band) or band < 0:
        raise ValueError("La banda debe ser un número finito no negativo.")

    if not callable(target_strategy):
        raise TypeError("target_strategy debe ser invocable.")

    def strategy(estado):
        current = float(estado["pos_actual"])

        if not isfinite(current):
            raise ValueError("La posición actual debe ser finita.")

        # No se permite operar fuera del cierre diario.
        if not estado["es_cierre"]:
            return current

        target = float(target_strategy(estado))

        if not isfinite(target):
            raise ValueError("La posición objetivo debe ser finita.")

        # Rebalancear solo si la diferencia supera estrictamente la banda.
        if abs(target - current) > band:
            return target

        return current

    strategy.band = band
    strategy.target_strategy = target_strategy
    return strategy
