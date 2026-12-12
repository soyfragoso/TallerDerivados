import pytest

from daily_band_strategy import make_daily_band_strategy


def test_intraday_never_rebalances():
    strategy = make_daily_band_strategy(10, lambda state: -1000)
    state = {"es_cierre": False, "pos_actual": -500}

    assert strategy(state) == -500


def test_rebalances_when_difference_exceeds_band():
    strategy = make_daily_band_strategy(10, lambda state: -520)
    state = {"es_cierre": True, "pos_actual": -500}

    assert strategy(state) == -520


def test_does_not_rebalance_when_difference_equals_band():
    strategy = make_daily_band_strategy(10, lambda state: -510)
    state = {"es_cierre": True, "pos_actual": -500}

    assert strategy(state) == -500


def test_does_not_rebalance_when_difference_is_inside_band():
    strategy = make_daily_band_strategy(10, lambda state: -505)
    state = {"es_cierre": True, "pos_actual": -500}

    assert strategy(state) == -500


def test_zero_band_reproduces_target():
    target = lambda state: -520.25
    strategy = make_daily_band_strategy(0, target)
    state = {"es_cierre": True, "pos_actual": -500}

    assert strategy(state) == target(state)


def test_intraday_does_not_call_target():
    def forbidden_target(state):
        raise AssertionError("No debe calcularse el objetivo intradía.")

    strategy = make_daily_band_strategy(10, forbidden_target)
    state = {"es_cierre": False, "pos_actual": -500}

    assert strategy(state) == -500


@pytest.mark.parametrize("band", [-1, float("nan"), float("inf")])
def test_invalid_band_is_rejected(band):
    with pytest.raises(ValueError):
        make_daily_band_strategy(band, lambda state: 0)


def test_non_finite_target_is_rejected():
    strategy = make_daily_band_strategy(10, lambda state: float("nan"))
    state = {"es_cierre": True, "pos_actual": -500}

    with pytest.raises(ValueError):
        strategy(state)
