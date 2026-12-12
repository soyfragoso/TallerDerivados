"""Funciones de referencia extraídas de la celda 12 oficial."""

from instrumented_engine import MULT, griegas

def sin_cubrir(estado):
    return 0.0


def baseline_bs(estado):
    if not estado["es_cierre"]:
        return estado["pos_actual"]
    S, r, q, f = estado["spot"], estado["r"], estado["q"], estado["fecha"]
    delta_cartera = 0.0
    for _, p in estado["cartera_activa"].iterrows():
        T = (p.vencimiento - f).days / 365
        if T > 0:
            delta_cartera += p.contratos * MULT * griegas(S, p.strike, T, r, q, 0.18, p.tipo)["delta"]
    return -delta_cartera


def calcular_he(err_alumno, err_baseline):
    # Efectividad de cobertura (Hedging Effectiveness) relativa al baseline, escalada por 10.
    return float(10.0 * max(0.0, 1.0 - err_alumno / err_baseline))
