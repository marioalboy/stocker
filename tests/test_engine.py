from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from stocker.broker import LiveTradingBlocked, Side
from stocker.config import LIVE_CONFIRM_ENV, LIVE_CONFIRM_VALUE, parse_config
from stocker.engine import Engine

from fakes import FakeBroker, make_bars

TZ = ZoneInfo("America/Sao_Paulo")
UP = [100, 100, 100, 100, 105, 110, 115, 120]


def config(**overrides):
    raw = {
        "dry_run": False,
        "risk": {"max_daily_loss": 500, "max_trades_per_day": 5},
        "instruments": [{
            "symbol": "WINZ26", "timeframe": "M5", "volume": 1, "max_volume": 2,
            "stop_distance": 300, "take_distance": 600,
            "strategy": {"name": "ma_cross", "fast": 2, "slow": 4},
        }],
    }
    raw.update(overrides)
    return parse_config(raw)


def engine(cfg, broker, hour=11, minute=0):
    clock = {"now": datetime(2026, 11, 27, hour, minute, tzinfo=TZ)}
    eng = Engine(cfg, broker, clock=lambda: clock["now"])
    eng.setup()
    return eng, clock


def test_refuses_real_account_by_default():
    broker = FakeBroker({"WINZ26": make_bars(UP)}, is_demo=False)
    with pytest.raises(LiveTradingBlocked):
        engine(config(), broker)
    assert not broker.connected


def test_real_account_needs_flag_and_env(monkeypatch):
    broker = FakeBroker({"WINZ26": make_bars(UP)}, is_demo=False)
    monkeypatch.setenv(LIVE_CONFIRM_ENV, "sim")
    with pytest.raises(LiveTradingBlocked):
        engine(config(allow_live=True), broker)
    monkeypatch.setenv(LIVE_CONFIRM_ENV, LIVE_CONFIRM_VALUE)
    engine(config(allow_live=True), broker)  # não levanta


def test_buys_on_signal_with_stops_rounded_to_tick():
    broker = FakeBroker({"WINZ26": make_bars([*UP[:-1], 120.3])})
    eng, _ = engine(config(), broker)
    eng.step()
    assert broker.positions["WINZ26"] == 1
    order = broker.orders[0]
    assert order["side"] is Side.BUY
    assert order["sl"] % 5 == 0 and order["tp"] % 5 == 0
    eng.step()  # mesma barra: não repete a ordem
    assert len(broker.orders) == 1


def test_dry_run_sends_nothing():
    broker = FakeBroker({"WINZ26": make_bars(UP)})
    eng, _ = engine(config(dry_run=True), broker)
    eng.step()
    assert broker.orders == []
    assert eng._sim_positions["WINZ26"] == 1


def test_no_entries_outside_window_but_flattens_at_close():
    broker = FakeBroker({"WINZ26": make_bars(UP)})
    eng, clock = engine(config(), broker, hour=17, minute=10)
    eng.step()
    assert broker.orders == []  # depois de stop_new_entries

    broker.positions["WINZ26"] = 1
    clock["now"] = clock["now"].replace(hour=17, minute=46)
    eng.step()
    assert broker.positions["WINZ26"] == 0


def test_day_finished_after_flatten_with_no_position():
    broker = FakeBroker({"WINZ26": make_bars(UP)})
    eng, clock = engine(config(), broker)
    eng.step()
    assert broker.positions["WINZ26"] == 1 and not eng.day_finished()
    clock["now"] = clock["now"].replace(hour=17, minute=46)
    assert not eng.day_finished()  # ainda posicionado
    eng.step()  # zeragem
    assert eng.day_finished()


def test_daily_loss_halts_and_flattens():
    broker = FakeBroker({"WINZ26": make_bars(UP)})
    eng, _ = engine(config(), broker)
    eng.step()
    assert broker.positions["WINZ26"] == 1
    broker.equity -= 600
    eng.step()
    assert broker.positions["WINZ26"] == 0
    assert eng.risk.halted


def test_short_disabled_for_stocks():
    cfg = config(instruments=[{
        "symbol": "PETR4", "volume": 100, "max_volume": 100, "allow_short": False,
        "strategy": {"name": "ma_cross", "fast": 2, "slow": 4},
    }])
    broker = FakeBroker({"PETR4": make_bars(list(reversed(UP)))})
    eng, _ = engine(cfg, broker)
    eng.step()
    assert broker.orders == []


def test_swing_instrument_is_not_flattened_at_close():
    cfg = config(instruments=[{
        "symbol": "PETR4", "timeframe": "D1", "volume": 100, "max_volume": 100,
        "allow_short": False, "day_trade": False,
        "strategy": {"name": "ma_cross", "fast": 2, "slow": 4},
    }])
    broker = FakeBroker({"PETR4": make_bars(UP)})
    eng, clock = engine(cfg, broker)
    eng.step()
    assert broker.positions["PETR4"] == 100
    clock["now"] = clock["now"].replace(hour=17, minute=46)
    eng.step()
    assert broker.positions["PETR4"] == 100  # dorme posicionado
    broker.equity -= 600
    eng.step()
    assert broker.positions["PETR4"] == 0  # a perda diária zera tudo, inclusive swing


def test_logs_one_line_per_closed_bar(caplog):
    broker = FakeBroker({"WINZ26": make_bars(UP)})
    eng, _ = engine(config(), broker)
    with caplog.at_level("INFO", logger="stocker.engine"):
        eng.step()
        eng.step()  # nenhuma barra nova: não repete a linha
    lines = [r.getMessage() for r in caplog.records if " barra " in r.getMessage()]
    assert len(lines) == 1
    assert "WINZ26 barra 2026-11-27 10:35 fech. 120 | sinal +1 | posição 0 -> 1" in lines[0]

    broker.cursor["WINZ26"] -= 1  # simula outra barra: o log volta a aparecer
    eng.slots[0].last_bar = None
    with caplog.at_level("INFO", logger="stocker.engine"):
        eng.step()
    assert sum(" barra " in r.getMessage() for r in caplog.records) == 2


def test_bar_log_includes_indicators_and_survives_describe_errors(caplog):
    bars = make_bars([100 + i * (1 if (i // 15) % 2 else -1) for i in range(200)])
    cfg = config(instruments=[{
        "symbol": "WINZ26", "timeframe": "M5", "volume": 1, "max_volume": 1,
        "strategy": {"name": "adx_trend", "adx_period": 14, "adx_min": 25},
    }])
    eng, _ = engine(cfg, FakeBroker({"WINZ26": bars}))
    with caplog.at_level("INFO", logger="stocker.engine"):
        eng.step()
    line = next(r.getMessage() for r in caplog.records if " barra " in r.getMessage())
    assert "adx=" in line and "+di=" in line and "-di=" in line and "atr=" in line

    def boom(_):
        raise RuntimeError("falhou")
    eng.slots[0].strategy.describe = boom
    eng.slots[0].last_bar = None
    caplog.clear()
    with caplog.at_level("INFO", logger="stocker.engine"):
        eng.step()  # não levanta
    assert any(" barra " in r.getMessage() for r in caplog.records)
