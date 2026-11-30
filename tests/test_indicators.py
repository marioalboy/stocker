import numpy as np
import pandas as pd
import pytest

from stocker import indicators as ind

from fakes import make_bars


def test_rsi_extremes_and_range():
    up = pd.Series(np.arange(1, 30, dtype=float))
    assert ind.rsi(up, 2).iloc[-1] == pytest.approx(100)
    assert ind.rsi(-up, 2).iloc[-1] == pytest.approx(0)
    mixed = pd.Series([10, 11, 10, 12, 11, 13, 12, 9, 14, 13], dtype=float)
    values = ind.rsi(mixed, 2).dropna()
    assert ((values >= 0) & (values <= 100)).all()


def test_rsi_wilder_by_hand():
    # período 2: alfa 1/2, primeira média = primeira variação (adjust=False)
    s = pd.Series([10.0, 12.0, 11.0])
    # ganhos: 2, 0 -> média 1.0 ; perdas: 0, 1 -> média 0.5 ; RS = 2 ; IFR = 66.67
    assert ind.rsi(s, 2).iloc[-1] == pytest.approx(100 - 100 / 3)


def test_atr_of_constant_range():
    bars = make_bars([100.0] * 30)  # máxima-mínima = 2, sem gaps
    assert ind.atr(bars, 14).iloc[-1] == pytest.approx(2.0)


def test_adx_strong_in_trend():
    bars = make_bars(np.arange(100, 160, dtype=float))
    a = ind.adx(bars, 14).iloc[-1]
    assert a["plus_di"] > a["minus_di"]
    assert a["adx"] > 50


def test_session_vwap_resets_each_day():
    idx = pd.to_datetime(["2026-11-26 10:00", "2026-11-26 10:05", "2026-11-27 10:00"])
    bars = pd.DataFrame(
        {"high": [10, 20, 50], "low": [10, 20, 50], "close": [10, 20, 50], "volume": [1, 3, 5]},
        index=idx,
    )
    vwap = ind.session_vwap(bars)
    assert vwap.iloc[1] == pytest.approx((10 * 1 + 20 * 3) / 4)
    assert vwap.iloc[2] == pytest.approx(50)


def test_bollinger_mid_and_width():
    s = pd.Series([1.0, 3.0] * 10)
    b = ind.bollinger(s, 20, 2).iloc[-1]
    assert b["mid"] == pytest.approx(2)
    assert b["upper"] - b["mid"] == pytest.approx(2)  # desvio padrão populacional = 1
