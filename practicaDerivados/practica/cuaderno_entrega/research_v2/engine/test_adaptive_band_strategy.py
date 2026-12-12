import math
from datetime import date, timedelta

import pytest

from adaptive_band_strategy import (
    _lagged_realized_volatility,
    make_adaptive_band_strategy,
)

LOWER = 0.11175192
UPPER = 0.14328935

BANDS_A = {"Baja": 50, "Media": 50, "Alta": 0}


def make_history(n=25, start=date(2023, 1, 1), spot=4000.0):
    return [
        (start + timedelta(days=i), spot)
        for i in range(n)
    ]


def make_state(history, current_date=date(2024, 1, 1), **kwargs):
    return {
        "fecha": current_date,
        "historial_spot": history,
        "es_cierre": True,
        "pos_actual": -500.0,
        **kwargs,
    }


def test_insufficient_history_returns_none():
    state = make_state(make_history(20))
    assert _lagged_realized_volatility(state) is None


def test_current_session_is_excluded():
    history = make_history(21)
    state = make_state(history)

    before = _lagged_realized_volatility(state)

    history.append((date(2024, 1, 1), 9000.0))
    after = _lagged_realized_volatility(state)

    assert before == after


def test_uses_only_previous_sessions():
    state = make_state(make_history(21))
    volatility = _lagged_realized_volatility(state)

    assert volatility == pytest.approx(0.0)


def test_intraday_never_calls_target():
    def forbidden_target(state):
        raise AssertionError("No debe calcularse el objetivo intradía.")

    strategy = make_adaptive_band_strategy(
        forbidden_target, LOWER, UPPER, BANDS_A
    )

    state = make_state(make_history(), es_cierre=False)

    assert strategy(state) == -500.0


def test_insufficient_history_behaves_like_zero_band():
    strategy = make_adaptive_band_strategy(
        lambda state: -520.0, LOWER, UPPER, BANDS_A
    )

    state = make_state(make_history(20))

    assert strategy(state) == -520.0


def test_low_regime_applies_low_band():
    strategy = make_adaptive_band_strategy(
        lambda state: -560.0, LOWER, UPPER, BANDS_A
    )

    state = make_state(make_history(21))

    assert strategy(state) == -560.0


def test_band_equal_difference_does_not_rebalance():
    strategy = make_adaptive_band_strategy(
        lambda state: -550.0, LOWER, UPPER, BANDS_A
    )

    state = make_state(make_history(21))

    assert strategy(state) == -500.0


def test_zero_band_always_rebalances_when_target_differs():
    strategy = make_adaptive_band_strategy(
        lambda state: -501.0,
        LOWER,
        UPPER,
        {"Baja": 0, "Media": 0, "Alta": 0},
    )

    state = make_state(make_history(21))

    assert strategy(state) == -501.0


@pytest.mark.parametrize(
    "lower,upper",
    [
        (0, 0.1),
        (0.2, 0.1),
        (float("nan"), 0.2),
        (0.1, float("inf")),
    ],
)
def test_invalid_thresholds_are_rejected(lower, upper):
    with pytest.raises(ValueError):
        make_adaptive_band_strategy(
            lambda state: 0, lower, upper, BANDS_A
        )


def test_invalid_bands_are_rejected():
    with pytest.raises(ValueError):
        make_adaptive_band_strategy(
            lambda state: 0,
            LOWER,
            UPPER,
            {"Baja": -1, "Media": 50, "Alta": 0},
        )


def test_missing_regime_band_is_rejected():
    with pytest.raises(ValueError):
        make_adaptive_band_strategy(
            lambda state: 0,
            LOWER,
            UPPER,
            {"Baja": 50, "Media": 50},
        )


def test_invalid_target_is_rejected():
    strategy = make_adaptive_band_strategy(
        lambda state: math.nan, LOWER, UPPER, BANDS_A
    )

    state = make_state(make_history(21))

    with pytest.raises(ValueError):
        strategy(state)
