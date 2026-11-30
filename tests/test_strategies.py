from datetime import time

import numpy as np
import pandas as pd
import pytest

from stocker.backtest import run_backtest
from stocker.strategy import (
    AdxTrend,
    BollingerVwapReversion,
    OpeningRangeBreakout,
    Rsi2Dip,
    build_strategy,
)

from fakes import make_bars


def day_bars(closes, day="2026-11-27", start="09:00", freq="5min"):
    return make_bars(closes, start=f"{day} {start}", freq=freq)


# -- rompimento da faixa de abertura ------------------------------------------------


def test_orb_buys_breakout_and_stops_at_opposite_side():
    # faixa 09:00-09:15 = 3 barras (máx 101, mín 99); rompe às 09:20, volta abaixo às 09:35
    closes = [100, 100, 100, 100, 102, 103, 98, 97, 103]
    s = OpeningRangeBreakout(range_minutes=15).target_series(day_bars(closes))
    assert list(s) == [0, 0, 0, 0, 1, 1, 0, 0, 0]  # só uma entrada por dia


def test_orb_short_target_and_daily_reset():
    closes = [100, 100, 100, 97, 96, 95, 94]
    bars = pd.concat([day_bars(closes), day_bars(closes, day="2026-11-30")])
    s = OpeningRangeBreakout(range_minutes=15, target_mult=1.0).target_series(bars)
    # faixa 99..101 (largura 2); venda em 97, alvo em 95
    first = list(s.iloc[:7])
    assert first == [0, 0, 0, -1, -1, 0, 0]
    assert list(s.iloc[7:]) == first  # o dia seguinte recomeça


def test_orb_respects_entry_until_and_max_range():
    closes = [100] * 30 + [110]  # rompe só às 11:30
    assert OpeningRangeBreakout(entry_until="11:00").target_series(day_bars(closes)).iloc[-1] == 0
    closes = [100, 100, 100, 105]
    assert OpeningRangeBreakout(max_range=1).target_series(day_bars(closes)).iloc[-1] == 0
    assert OpeningRangeBreakout(max_range=5).target_series(day_bars(closes)).iloc[-1] == 1


def test_orb_validates_params():
    with pytest.raises(ValueError):
        OpeningRangeBreakout(stop="x")
    with pytest.raises(ValueError):
        OpeningRangeBreakout(range_minutes=60, entry_until="09:30")


# -- volta à média --------------------------------------------------------------------


def test_bollinger_vwap_buys_stretch_and_exits_at_mean():
    rng = np.random.default_rng(1)
    closes = list(100 + rng.normal(0, 0.3, 30)) + [95, 96, 100.5]
    s = BollingerVwapReversion(period=20, width=2, skip_first_bars=0, atr_period=5).target_series(
        day_bars(closes)
    )
    assert s.iloc[30] == 1  # queda abaixo da banda e da VWAP
    assert s.iloc[-1] == 0  # voltou à média


def test_bollinger_vwap_stop_and_time_exit():
    closes = [100.0, 100.5] * 15 + [96, 80]
    s = BollingerVwapReversion(skip_first_bars=0, atr_period=5, stop_atr=2).target_series(
        day_bars(closes)
    )
    assert s.iloc[-2] == 1 and s.iloc[-1] == 0  # stop
    closes = [100.0, 100.5] * 15 + [96, 95.9, 95.8, 95.7]
    s = BollingerVwapReversion(
        skip_first_bars=0, atr_period=5, stop_atr=50, max_bars=2
    ).target_series(day_bars(closes))
    assert list(s.iloc[-4:]) == [1, 1, 0, 1]  # sai por tempo; ainda esticado, entra de novo


def test_bollinger_vwap_skips_first_bars_of_day():
    closes = [100.0, 100.5] * 15 + [96]
    bars = day_bars(closes, start="08:00")  # a barra da queda é a 31ª do dia
    assert BollingerVwapReversion(skip_first_bars=31).target_series(bars).iloc[-1] == 0
    assert BollingerVwapReversion(skip_first_bars=30).target_series(bars).iloc[-1] == 1


# -- tendência com ADX -----------------------------------------------------------------


def test_adx_trend_rides_trend_and_trails_stop():
    closes = list(np.full(30, 100.0)) + list(np.arange(101, 141, dtype=float)) + [120]
    strat = AdxTrend(adx_period=5, atr_period=5, adx_min=20, atr_mult=3, intraday=False)
    s = strat.target_series(make_bars(closes))
    assert s.iloc[-2] == 1  # comprado na alta
    assert s.iloc[-1] != 1  # a queda de 20 pontos passa do stop móvel


def test_adx_trend_short_and_intraday_reset():
    closes = list(np.full(20, 100.0)) + list(np.arange(99, 79, -1, dtype=float))
    bars = make_bars(closes, start="2026-11-27 10:00", freq="15min")
    strat = AdxTrend(adx_period=5, atr_period=5, adx_min=20, intraday=True)
    assert strat.target_series(bars).iloc[-1] == -1
    nxt = make_bars([79.0], start="2026-11-30 10:00", freq="15min")
    both = pd.concat([bars, nxt])
    assert strat.target_series(both).iloc[-1] == 0
    assert AdxTrend(adx_period=5, atr_period=5, adx_min=20, intraday=False).target_series(
        both
    ).iloc[-1] == -1


# -- IFR(2) ----------------------------------------------------------------------------


def test_rsi2_buys_dip_in_uptrend_and_exits_above_prior_highs():
    closes = list(np.arange(100, 160, dtype=float)) + [154, 150, 156, 161]
    bars = make_bars(closes, start="2026-01-01", freq="D")
    s = Rsi2Dip(trend_period=50).target_series(bars)
    # IFR(2) ~7 em 150: compra; 156 passa da máxima dos 2 dias anteriores (155): sai
    assert list(s.iloc[-4:]) == [0, 1, 0, 0]


def test_rsi2_trend_filter_and_time_exit():
    closes = list(np.arange(130, 100, -1, dtype=float)) + [95, 90]
    bars = make_bars(closes, start="2026-01-01", freq="D")
    assert Rsi2Dip(trend_period=20).target_series(bars).sum() == 0  # baixa: não compra
    closes = list(np.arange(100, 130, dtype=float)) + [118, 117, 116, 115]
    bars = make_bars(closes, start="2026-01-01", freq="D")
    s = Rsi2Dip(trend_period=0, max_bars=2).target_series(bars)
    assert list(s.iloc[-4:]) == [1, 1, 0, 1]  # sai por tempo e pode entrar de novo


def test_registry_builds_all():
    for spec in (
        {"name": "opening_range", "range_minutes": 30},
        {"name": "bollinger_vwap", "exit_at": "vwap"},
        {"name": "adx_trend", "adx_min": 20},
        {"name": "rsi2", "entry_level": 25},
    ):
        build_strategy(spec)


# -- regras de sessão no backtest --------------------------------------------------------


class Always:
    warmup = 1

    def __init__(self, value):
        self.value = value

    def target_series(self, bars):
        return pd.Series(self.value, index=bars.index)


def test_backtest_flattens_at_session_end_and_respects_entry_window():
    bars = pd.concat([
        day_bars([100, 101, 102, 103], start="17:35"),  # 17:35..17:50
        day_bars([110, 111, 112], day="2026-11-30", start="09:00"),
    ])
    result = run_backtest(bars, Always(1), entry_start=time(9, 5), entry_end=time(17, 0),
                          flatten_at=time(17, 45))
    # dia 1: fora da janela de entrada, não abre; dia 2: entra às 09:05
    assert len(result.trades) == 1
    assert result.trades[0].entry_time == pd.Timestamp("2026-11-30 09:05")

    result = run_backtest(bars, Always(1), flatten_at=time(17, 45))
    first = result.trades[0]
    assert first.exit_reason == "zeragem"
    assert first.exit_time == pd.Timestamp("2026-11-27 17:45")


def test_backtest_flattens_when_day_ends_before_flatten_time():
    bars = pd.concat([
        day_bars([100, 101, 102], start="16:00"),
        day_bars([90, 91], day="2026-11-30", start="09:00"),
    ])
    result = run_backtest(bars, Always(1), flatten_at=time(17, 45))
    first = result.trades[0]
    assert first.exit_reason == "zeragem"
    assert first.exit_price == 102  # fechamento da última barra do dia, sem pegar o gap
