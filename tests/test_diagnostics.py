from datetime import datetime
from types import SimpleNamespace as NS
from zoneinfo import ZoneInfo

import numpy as np

from stocker.broker.mt5 import MT5Broker
from stocker.config import Config, InstrumentConfig, MT5Config
from stocker.diagnostics import run_check

NOW = datetime(2026, 11, 30, 11, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
NOW_EPOCH = int(NOW.replace(tzinfo=ZoneInfo("UTC")).timestamp())  # servidor em horário local


class FakeMT5:
    """Imita o pacote MetaTrader5 o suficiente para o diagnóstico."""

    ACCOUNT_MARGIN_MODE_RETAIL_NETTING = 0
    ACCOUNT_MARGIN_MODE_RETAIL_HEDGING = 2
    ACCOUNT_TRADE_MODE_DEMO = 0
    SYMBOL_TRADE_MODE_FULL = 4
    TIMEFRAME_M5 = 5
    TRADE_ACTION_DEAL = 1
    ORDER_TYPE_BUY, ORDER_TYPE_SELL = 0, 1
    POSITION_TYPE_BUY = 0
    ORDER_TIME_DAY = 1
    ORDER_FILLING_FOK, ORDER_FILLING_IOC, ORDER_FILLING_RETURN = 0, 1, 2
    TRADE_RETCODE_DONE, TRADE_RETCODE_DONE_PARTIAL = 10009, 10010
    __version__ = "5.0.fake"

    def __init__(self, demo=True):
        self.demo = demo
        self.net = 0.0
        self.requests = []

    def initialize(self, **kw):
        return True

    def shutdown(self):
        pass

    def last_error(self):
        return (0, "ok")

    def terminal_info(self):
        return NS(name="Clear MT5", company="Clear", build=5000, connected=True,
                  trade_allowed=True, tradeapi_disabled=False, maxbars=100_000)

    def account_info(self):
        return NS(login=123, server="Clear-Demo", trade_mode=0 if self.demo else 2,
                  margin_mode=0, balance=1e5, equity=1e5, currency="BRL", trade_expert=True)

    def symbol_select(self, symbol, enable):
        return symbol.startswith("WIN")

    def symbol_info(self, symbol):
        return NS(description="Mini Ibovespa", trade_tick_size=5.0, point=1.0,
                  trade_tick_value=1.0, volume_min=1.0, volume_step=1.0, volume_max=1000.0,
                  trade_mode=4, filling_mode=1)

    def symbol_info_tick(self, symbol):
        self.tick_calls = getattr(self, "tick_calls", 0) + 1
        if self.tick_calls == 1:
            return None  # recém-adicionado ao Market Watch: ainda sem tick
        return NS(time=NOW_EPOCH - 5, bid=130000.0, ask=130005.0, last=130005.0)

    def symbols_get(self, group):
        return [NS(name="WINZ26"), NS(name="WIN$N"), NS(name="WIN$")]

    def copy_rates_from_pos(self, symbol, tf, start, count):
        n = min(count, 300)
        times = NOW_EPOCH - 300 * np.arange(n, 0, -1)
        rec = np.zeros(n, dtype=[("time", "i8"), ("open", "f8"), ("high", "f8"), ("low", "f8"),
                                 ("close", "f8"), ("tick_volume", "i8"), ("real_volume", "i8")])
        rec["time"], rec["close"], rec["real_volume"] = times, 130000.0, 10
        return rec

    def positions_get(self, symbol):
        return [NS(volume=abs(self.net), type=0 if self.net > 0 else 1)] if self.net else []

    def order_send(self, request):
        self.requests.append(request)
        sign = 1 if request["type"] == self.ORDER_TYPE_BUY else -1
        self.net += sign * request["volume"]
        return NS(retcode=10009, order=len(self.requests), price=request["price"],
                  volume=request["volume"], comment="done")


def make(demo=True):
    broker = MT5Broker.__new__(MT5Broker)
    broker.config, broker.allow_live, broker._connected = MT5Config(), True, False
    broker.mt5 = FakeMT5(demo)
    config = Config(instruments=(InstrumentConfig("WIN$AUTO", point_value=0.20),))
    return broker, config


def test_check_reports_everything_ok():
    broker, config = make()
    lines = []
    assert run_check(config, broker, out=lines.append, now=NOW)
    text = "\n".join(lines)
    assert "WIN$AUTO -> WINZ26" in text
    assert "valor do ponto 0.2 R$ (bate com o config)" in text
    assert "cotação ao vivo" in text
    assert "WIN$, WIN$N" in text
    assert broker.mt5.requests == []  # sem --order-test, nenhuma ordem


def test_order_test_buys_and_flattens_on_demo():
    broker, config = make()
    lines = []
    ok = run_check(config, broker, order_test="WIN$AUTO", confirm=lambda q: True,
                   out=lines.append, now=NOW)
    assert ok, "\n".join(lines)
    reqs = broker.mt5.requests
    assert [r["type"] for r in reqs] == [0, 1]
    assert reqs[0]["sl"] < reqs[0]["price"] < reqs[0]["tp"]
    assert broker.mt5.net == 0


def test_order_test_refused_on_real_account():
    broker, config = make(demo=False)
    lines = []
    assert not run_check(config, broker, order_test="WIN$AUTO", confirm=lambda q: True,
                         out=lines.append, now=NOW)
    assert broker.mt5.requests == []


def test_order_test_can_be_declined():
    broker, config = make()
    run_check(config, broker, order_test="WIN$AUTO", confirm=lambda q: False,
              out=lambda s: None, now=NOW)
    assert broker.mt5.requests == []
