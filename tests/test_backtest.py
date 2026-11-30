import pytest

from stocker.backtest import run_backtest
from stocker.strategy import MovingAverageCross, build_strategy

from fakes import make_bars


def test_build_strategy_validates():
    assert isinstance(build_strategy({"name": "ma_cross", "fast": 3, "slow": 5}), MovingAverageCross)
    with pytest.raises(ValueError):
        build_strategy({"name": "inexistente"})
    with pytest.raises(ValueError):
        build_strategy({"name": "ma_cross", "fast": 10, "slow": 5})


def test_ma_cross_follows_trend():
    strat = MovingAverageCross(fast=2, slow=4)
    up = make_bars([10, 11, 12, 13, 14, 15])
    down = make_bars([15, 14, 13, 12, 11, 10])
    assert strat.target_position(up) == 1
    assert strat.target_position(down) == -1
    assert strat.target_position(up.iloc[:3]) == 0  # sem barras suficientes


def test_backtest_executes_on_next_open_and_counts_costs():
    bars = make_bars([10, 10, 10, 10, 11, 12, 13, 14, 15, 16])
    result = run_backtest(bars, MovingAverageCross(2, 4), volume=1, point_value=1.0,
                          cost_per_side=0.1, allow_short=False)
    assert len(result.trades) == 1
    trade = result.trades[0]
    assert trade.direction == 1
    # sinal no fechamento da barra 4 (11), execução na abertura da barra 5 (=11)
    assert trade.entry_price == 11
    assert trade.exit_reason == "fim dos dados"
    assert result.net_pnl == pytest.approx(16 - 11 - 0.2)


def test_backtest_stop_has_priority_and_blocks_reentry():
    bars = make_bars([10, 10, 10, 10, 11, 12, 13, 14, 15, 16])
    bars.loc[bars.index[6], "low"] = 5  # barra que derruba o stop
    result = run_backtest(bars, MovingAverageCross(2, 4), stop_distance=3, take_distance=100,
                          allow_short=False)
    assert [t.exit_reason for t in result.trades] == ["stop"]
    assert result.trades[0].pnl == pytest.approx(-3)
    assert result.max_drawdown == pytest.approx(3)


def test_backtest_stop_com_salto_executa_na_abertura():
    bars = make_bars([10, 10, 10, 10, 11, 12, 13, 14, 15, 16])
    # entrada a 11 na barra 5, stop em 8; a barra 6 já abre em 6 (salto além do stop)
    bars.loc[bars.index[6], ["open", "low"]] = [6, 5]
    result = run_backtest(bars, MovingAverageCross(2, 4), stop_distance=3, allow_short=False)
    assert result.trades[0].exit_reason == "stop"
    assert result.trades[0].exit_price == 6  # não 8: o stop não protege contra o salto
    assert result.trades[0].pnl == pytest.approx(-5)
