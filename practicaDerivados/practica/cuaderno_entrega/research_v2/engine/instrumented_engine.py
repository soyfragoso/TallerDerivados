# ==============================================================================
# NO MODIFICAR ESTA CELDA
# ==============================================================================
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from scipy.stats import norm
from scipy.optimize import brentq

plt.rcParams.update({"figure.figsize": (11, 4.5), "figure.dpi": 110, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": .25, "font.size": 10})
AZUL, NARANJA, VERDE, ROJO, GRIS, NEGRO = "#2a78d6", "#eb6834", "#1baf7a", "#e34948", "#8a8984", "#222222"

MULT = 100.0          # 100 $ por punto de SPX
Q_DIV = 0.012         # dividendo continuo de referencia (1,2 %)
COSTE_BPS = 2.5       # coste de transacción en el subyacente (2,5 bps = 0,025 %)

def cargar_datos(carpeta="datos"):
    cartera = pd.read_csv(f"{carpeta}/cartera.csv", parse_dates=["fecha_inicio", "vencimiento"])
    spx_h   = pd.read_csv(f"{carpeta}/spx_horario.csv", parse_dates=["timestamp", "fecha"])
    opt_d   = pd.read_csv(f"{carpeta}/opciones_diario.csv", parse_dates=["fecha", "vencimiento"])
    tbill   = pd.read_csv(f"{carpeta}/tbill_3m.csv", parse_dates=["fecha"], index_col="fecha").tbill_3m / 100
    return {"cartera": cartera, "spx_h": spx_h, "opt_d": opt_d, "tbill": tbill}

def bs(S, K, T, r, q, sigma, tipo="C"):
    if T <= 0:
        return max(S - K, 0.0) if tipo == "C" else max(K - S, 0.0)
    sqT = np.sqrt(T)
    d1  = (np.log(S / K) + (r - q + sigma**2 / 2) * T) / (sigma * sqT)
    d2  = d1 - sigma * sqT
    if tipo == "C":
        return S * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    return K * np.exp(-r * T) * norm.cdf(-d2) - S * np.exp(-q * T) * norm.cdf(-d1)

def griegas(S, K, T, r, q, sigma, tipo="C"):
    # Unidades (por opción unitaria; multiplicar por contratos * MULT para $ de cartera):
    #   delta : cambio en precio por +1 punto de SPX
    #   gamma : cambio en delta por +1 punto de SPX
    #   theta : cambio en precio por +1 día calendario
    #   vega  : cambio en precio por +1 punto porcentual (+1 %) de IV
    if T <= 0:
        d = (1.0 if S > K else 0.0) if tipo == "C" else (-1.0 if S < K else 0.0)
        return {"delta": d, "gamma": 0.0, "theta": 0.0, "vega": 0.0}
    sqT = np.sqrt(T)
    d1  = (np.log(S / K) + (r - q + sigma**2 / 2) * T) / (sigma * sqT)
    d2  = d1 - sigma * sqT
    eq, er, nd1 = np.exp(-q * T), np.exp(-r * T), norm.pdf(d1)
    gamma = eq * nd1 / (S * sigma * sqT)
    vega  = S * eq * nd1 * sqT / 100
    t_vol = -S * eq * nd1 * sigma / (2 * sqT)
    if tipo == "C":
        delta = eq * norm.cdf(d1)
        theta = (t_vol - r * K * er * norm.cdf(d2) + q * S * eq * norm.cdf(d1)) / 365
    else:
        delta = -eq * norm.cdf(-d1)
        theta = (t_vol + r * K * er * norm.cdf(-d2) - q * S * eq * norm.cdf(-d1)) / 365
    return {"delta": delta, "gamma": gamma, "theta": theta, "vega": vega}

def iv(precio, S, K, T, r, q, tipo="C"):
    if T <= 0 or precio <= 0:
        return np.nan
    try:
        return brentq(lambda sig: bs(S, K, T, r, q, sig, tipo) - precio, 1e-4, 4.0)
    except ValueError:
        return np.nan

def evaluar_estrategia(estrategia_fn, datos, coste_bps=COSTE_BPS):
    '''Motor oficial de backtest: ejecuta `estrategia_fn(estado)` en cada barra horaria y evalúa P&L EOD.'''
    cartera = datos["cartera"]
    spx_h   = datos["spx_h"].sort_values("timestamp").reset_index(drop=True)
    opt_d   = datos["opt_d"]
    tbill   = datos["tbill"]

    # Índice rápido de precios de opciones por (fecha, vencimiento, strike, tipo)
    precios_map = opt_d.set_index(["fecha", "vencimiento", "strike", "tipo"])["mid"].to_dict()
    fechas_unicas = sorted(spx_h["fecha"].unique())
    cierre_por_dia = spx_h.groupby("fecha")["timestamp"].max().to_dict()
    ultima_iv = {}

    def valor_cartera_eod(fecha, spot, r_t):
        total = 0.0
        precios_dia = {}
        ivs_observadas = {}
        act = cartera[(cartera.fecha_inicio <= fecha) & (cartera.vencimiento >= fecha)]
        for _, p in act.iterrows():
            id_opt = (p.vencimiento, p.strike, p.tipo)
            clave = (fecha, *id_opt)
            dias = (p.vencimiento - fecha).days
            if dias == 0:
                val = max(spot - p.strike, 0.0) if p.tipo == "C" else max(p.strike - spot, 0.0)
            elif clave in precios_map:
                val = precios_map[clave]
                sig_obs = iv(val, spot, p.strike, dias / 365, r_t, Q_DIV, p.tipo)
                if np.isfinite(sig_obs):
                    ultima_iv[id_opt] = sig_obs
                    ivs_observadas[id_opt] = sig_obs
            else:
                val = bs(spot, p.strike, dias / 365, r_t, Q_DIV, ultima_iv.get(id_opt, 0.15), p.tipo)
            total += p.contratos * val * MULT
            precios_dia[id_opt] = val
        return total, precios_dia, ivs_observadas

    pos_spx = 0.0       # unidades equivalentes de SPX (ya escaladas por MULT=100 en el cálculo de $)
    caja = 0.0
    costes_totales = 0.0
    turnover_notional = 0.0
    costes_por_dia = 0.0
    turnover_por_dia = 0.0
    ultimos_precios_opt = {}
    ultimas_ivs_observadas = {}
    ult_fecha = None
    ult_spot = None
    hist_spots = []
    resultados_eod = []

    for _, barra in spx_h.iterrows():
        ts, fecha, hora, spot = barra.timestamp, barra.fecha, int(barra.hora), float(barra.close)
        r_t = float(tbill.asof(fecha))
        es_cierre = (ts == cierre_por_dia[fecha])
        hist_spots.append((ts, spot))

        # Intereses y dividendos al cambiar de día
        if ult_fecha is not None and fecha != ult_fecha:
            dt = (fecha - ult_fecha).days / 365
            caja = caja * np.exp(r_t * dt) + pos_spx * ult_spot * Q_DIV * dt

        # Opciones activas hoy (fecha_inicio <= fecha <= vencimiento)
        activas = cartera[(cartera.fecha_inicio <= fecha) & (cartera.vencimiento >= fecha)].copy()

        # Al cierre, actualizamos precios reales de opciones ANTES de pasar `estado` (sin look-ahead intradía)
        if es_cierre:
            mtm_opt, precios_hoy, ivs_hoy = valor_cartera_eod(
                fecha, spot, r_t
            )
            ultimos_precios_opt = precios_hoy
            ultimas_ivs_observadas = ivs_hoy
            # Alta de nuevas opciones que entran hoy (descontamos/cobramos su prima en caja -> sin salto artificial de P&L)
            if fecha > fechas_unicas[0]:
                for _, p in cartera[cartera.fecha_inicio == fecha].iterrows():
                    val_in = precios_hoy[(p.vencimiento, p.strike, p.tipo)]
                    caja -= p.contratos * val_in * MULT
            # Liquidación en efectivo de opciones que vencen hoy
            for _, p in cartera[cartera.vencimiento == fecha].iterrows():
                payoff = max(spot - p.strike, 0.0) if p.tipo == "C" else max(p.strike - spot, 0.0)
                caja += p.contratos * payoff * MULT
                mtm_opt -= p.contratos * payoff * MULT

        estado = {
            "timestamp": ts,
            "fecha": fecha,
            "hora": hora,
            "es_cierre": es_cierre,
            "spot": spot,
            "r": r_t,
            "q": Q_DIV,
            "pos_actual": pos_spx,
            "cartera_activa": activas,
            "precios_opciones": ultimos_precios_opt,
            "ivs_mercado": ultimas_ivs_observadas,
            "historial_spot": hist_spots,
        }

        # Llamamos a la estrategia del alumno (devuelve unidades objetivo de SPX; 1 unidad = 1 $ por punto)
        pos_obj = float(estrategia_fn(estado))
        trade = pos_obj - pos_spx
        if trade != 0.0:
            notional = abs(trade) * spot
            coste = notional * (coste_bps / 1e4)
            caja -= trade * spot + coste
            costes_totales += coste
            turnover_notional += notional
            costes_por_dia += coste
            turnover_por_dia += notional
            pos_spx = pos_obj

        if es_cierre:
            valor_total = mtm_opt + pos_spx * spot + caja
            resultados_eod.append({
                "fecha": fecha,
                "spot": spot,
                "mtm_opt": mtm_opt,
                "pos_spx": pos_spx,
                "caja": caja,
                "valor_total": valor_total,
                "costes_dia": costes_por_dia,
                "turnover_dia": turnover_por_dia,
            })
            costes_por_dia = 0.0
            turnover_por_dia = 0.0
        ult_fecha, ult_spot = fecha, spot

    res = pd.DataFrame(resultados_eod).set_index("fecha")
    res["pnl_acum"] = res["valor_total"] - res["valor_total"].iloc[0]
    res["pnl_diario"] = res["valor_total"].diff().fillna(0.0)

    pnl_d = res["pnl_diario"].iloc[1:]
    std  = float(pnl_d.std(ddof=0))
    err_anual = std * np.sqrt(252) + costes_totales * (252 / len(pnl_d))
    mdd  = float((res["pnl_acum"] - res["pnl_acum"].cummax()).min())
    metricas = {
        "Error anual ($)": err_anual,
        "Std diario ($)": std,
        "P&L final ($)": float(res["pnl_acum"].iloc[-1]),
        "Max Drawdown ($)": mdd,
        "Costes ($)": costes_totales,
    }
    return res, metricas
