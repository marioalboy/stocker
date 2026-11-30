import numpy as np
import pandas as pd
import pytest

from stocker.swing import (
    annual_stats,
    buy_and_hold,
    calendar_returns,
    entry_signals,
    simulate,
)


def daily(rows, start="2026-01-01"):
    """rows: (open, high, low, close) por dia útil."""
    idx = pd.bdate_range(start, periods=len(rows))
    df = pd.DataFrame(rows, index=idx, columns=["open", "high", "low", "close"], dtype=float)
    df["volume"] = 1
    return df


def test_breakout_e_sma_cross():
    bars = daily([(10, 10, 10, c) for c in [10, 11, 10, 12, 11, 13]])
    assert entry_signals(bars, "breakout", 2).tolist() == [False, False, False, True, False, True]
    bars = daily([(10, 10, 10, c) for c in [10, 10, 9, 9, 12, 13]])
    # média de 2: cruza para cima só no dia 4 (9 -> 12)
    assert entry_signals(bars, "sma_cross", 2).tolist() == [False, False, False, False, True, False]
    with pytest.raises(ValueError):
        entry_signals(bars, "outra", 2)


def test_stop_sobe_com_o_preco_e_nunca_desce():
    rows = [(100, 100, 100, 100), (100, 100, 100, 101),  # sinal no dia 1
            (100, 106, 99, 105),    # entra a 100 (stop 90); fecha 105 -> stop 94,5
            (105, 120, 104, 120),   # fecha 120 -> stop 108
            (118, 119, 110, 112),   # cai, mas stop fica em 108
            (111, 111, 107, 108)]   # mínima 107 toca 108 -> sai a 108
    res = simulate(daily(rows), "breakout", 1, stop_pct=0.10, cost_pct=0)
    (t,) = res.trades
    assert t.entry_price == 100 and t.exit_price == pytest.approx(108)
    assert t.exit_reason == "stop" and t.ret == pytest.approx(0.08)
    assert res.equity.iloc[-1] == pytest.approx(1.08)
    assert res.in_market.tolist() == [False, False, True, True, True, True]


def test_salto_abaixo_do_stop_sai_na_abertura():
    rows = [(100, 100, 100, 100), (100, 100, 100, 101),
            (100, 101, 99, 100),    # entra a 100, stop 90
            (80, 82, 78, 81)]       # abre 80, abaixo do stop: sai a 80, não a 90
    (t,) = simulate(daily(rows), "breakout", 1, stop_pct=0.10, cost_pct=0).trades
    assert t.exit_price == 80 and t.exit_reason == "stop (salto)"


def test_custos_e_posicao_em_aberto():
    rows = [(100, 100, 100, 100), (100, 100, 100, 101), (100, 110, 100, 110)]
    (t,) = simulate(daily(rows), "breakout", 1, stop_pct=0.10, cost_pct=0.01).trades
    assert t.exit_reason == "em aberto"
    assert t.ret == pytest.approx(1.10 * 0.99 ** 2 - 1)


def test_dinheiro_parado_rende_a_taxa():
    bars = daily([(100, 100, 100, 100)] * 5)  # nunca dá sinal
    rate = pd.Series(0.01, index=bars.index)
    res = simulate(bars, "breakout", 10, stop_pct=0.1, cost_pct=0, cash_rate=rate)
    assert res.trades == []
    assert res.equity.iloc[-1] == pytest.approx(1.01 ** 5)


def test_buy_and_hold_e_estatisticas_anuais():
    idx = pd.bdate_range("2024-01-01", "2025-12-31")
    close = pd.Series(np.linspace(100, 121, len(idx)), index=idx)
    bars = pd.DataFrame({"open": close, "high": close, "low": close, "close": close})
    eq = buy_and_hold(bars, cost_pct=0)
    stats = annual_stats(eq)
    assert stats["cagr"] == pytest.approx(1.21 ** (1 / stats["years"]) - 1)
    assert stats["max_dd"] == 0
    yearly = calendar_returns(eq)
    assert list(yearly.index) == [2024, 2025]
    assert (1 + yearly).prod() == pytest.approx(1.21)
