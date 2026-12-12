import pandas as pd
import pytest

from market_iv_strategy import make_market_iv_strategy


FECHA = pd.Timestamp("2024-01-02")
VENCIMIENTO = pd.Timestamp("2024-03-15")


def fake_greeks(S, K, T, r, q, sigma, tipo):
    # Delta artificial igual a sigma para verificar qué IV se utiliza.
    return {"delta": sigma}


def make_state(
    *,
    es_cierre=True,
    pos_actual=0.0,
    ivs_mercado=None,
    vencimiento=VENCIMIENTO,
):
    cartera = pd.DataFrame(
        [{
            "vencimiento": vencimiento,
            "strike": 4500.0,
            "tipo": "P",
            "contratos": 2,
        }]
    )

    return {
        "fecha": FECHA,
        "es_cierre": es_cierre,
        "pos_actual": pos_actual,
        "spot": 4744.18,
        "r": 0.05213,
        "q": 0.012,
        "cartera_activa": cartera,
        "ivs_mercado": ivs_mercado or {},
    }


def test_intraday_keeps_current_position():
    strategy = make_market_iv_strategy(fake_greeks)

    state = make_state(es_cierre=False, pos_actual=123.0)

    assert strategy(state) == 123.0


def test_uses_observed_market_iv():
    strategy = make_market_iv_strategy(fake_greeks)

    key = (VENCIMIENTO, 4500.0, "P")
    state = make_state(ivs_mercado={key: 0.25})

    # -2 contratos * 100 * delta(0.25)
    assert strategy(state) == pytest.approx(-50.0)


def test_uses_18_percent_fallback_without_observation():
    strategy = make_market_iv_strategy(fake_greeks)

    state = make_state(ivs_mercado={})

    assert strategy(state) == pytest.approx(-36.0)


def test_uses_fallback_for_invalid_observed_iv():
    strategy = make_market_iv_strategy(fake_greeks)

    key = (VENCIMIENTO, 4500.0, "P")
    state = make_state(ivs_mercado={key: float("nan")})

    assert strategy(state) == pytest.approx(-36.0)


def test_ignores_expired_contract():
    strategy = make_market_iv_strategy(fake_greeks)

    state = make_state(
        vencimiento=pd.Timestamp("2024-01-01")
    )

    assert strategy(state) == pytest.approx(0.0)


def test_rejects_invalid_fallback():
    with pytest.raises(ValueError):
        make_market_iv_strategy(fake_greeks, fallback_iv=0)


def test_rejects_non_callable_greeks():
    with pytest.raises(TypeError):
        make_market_iv_strategy(None)
